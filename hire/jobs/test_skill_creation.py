from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.forms import modelform_factory
from django.core.management import call_command
from io import StringIO
from django.test import Client, TestCase

from accounts.models import UserRole
from .models import Skill


class SkillCreationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username='catalog-recruiter')
        cls.seeker = User.objects.create_user(username='catalog-seeker')
        cls.staff = User.objects.create_user(username='catalog-staff', is_staff=True)
        UserRole.objects.create(user=cls.recruiter, role='recruiter')

    def test_only_recruiters_and_authorized_admins_can_create(self):
        self.assertEqual(self.client.post('/jobs/skills/new/', {'name': 'Docker'}).status_code, 403)
        for user in [self.seeker, self.staff]:
            self.client.force_login(user)
            self.assertEqual(self.client.post('/jobs/skills/new/', {'name': 'Docker'}).status_code, 403)
        self.assertFalse(Skill.objects.exists())
        self.staff.user_permissions.add(Permission.objects.get(codename='add_skill', content_type__app_label='jobs'))
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post('/jobs/skills/new/', {'name': 'Docker'}).status_code, 201)

    def test_create_trims_whitespace_and_reuses_case_insensitive_duplicates(self):
        self.client.force_login(self.recruiter)
        first = self.client.post('/jobs/skills/new/', {'name': '  Machine   Learning  '})
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()['skill']['name'], 'Machine Learning')
        second = self.client.post('/jobs/skills/new/', {'name': 'machine learning'})
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()['skill']['id'], second.json()['skill']['id'])
        self.assertEqual(Skill.objects.count(), 1)

    def test_unicode_duplicates_are_reused(self):
        skill = Skill.objects.create(name='Écriture')
        self.client.force_login(self.recruiter)
        response = self.client.post('/jobs/skills/new/', {'name': 'E\u0301CRITURE'})
        self.assertEqual(response.json()['skill']['id'], skill.pk)
        self.assertEqual(Skill.objects.count(), 1)

    def test_invalid_names_and_get_do_not_create(self):
        self.client.force_login(self.recruiter)
        for name in ['', '   ', 'x' * 81]:
            with self.subTest(name=name):
                self.assertEqual(self.client.post('/jobs/skills/new/', {'name': name}).status_code, 400)
        self.assertEqual(self.client.get('/jobs/skills/new/').status_code, 405)
        self.assertFalse(Skill.objects.exists())

    def test_creation_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.recruiter)
        self.assertEqual(client.post('/jobs/skills/new/', {'name': 'Docker'}).status_code, 403)

    def test_exact_match_detected_even_if_excluded_or_beyond_first_ten(self):
        exact = Skill.objects.create(name='Python')
        for i in range(12):
            Skill.objects.create(name=f'A{i} Python')
        data = self.client.get('/jobs/skills/', {'q': 'PYTHON', 'selected': exact.pk}).json()
        self.assertTrue(data['exact_match'])

    def test_exact_match_is_first_even_with_many_partial_matches(self):
        exact = Skill.objects.create(name='Python')
        for i in range(12):
            Skill.objects.create(name=f'A{i} Python')
        data = self.client.get('/jobs/skills/', {'q': 'Python'}).json()
        self.assertEqual(data['results'][0]['id'], exact.pk)

    def test_search_matches_the_same_unicode_key_used_for_duplicates(self):
        skill = Skill.objects.create(name='Straße')
        data = self.client.get('/jobs/skills/', {'q': 'STRASSE'}).json()
        self.assertEqual(data['results'], [{'id': skill.pk, 'name': 'Straße'}])

    def test_model_validation_prevents_admin_case_duplicates(self):
        Skill.objects.create(name='Docker')
        with self.assertRaises(ValidationError):
            Skill(name=' docker ').full_clean()

    def test_admin_form_rejects_duplicate_without_exposing_internal_key(self):
        Skill.objects.create(name='Docker')
        AdminForm = modelform_factory(Skill, fields=['name'])
        form = AdminForm(data={'name': 'DOCKER'})
        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)

    def test_demo_seed_reuses_existing_catalog_casing(self):
        python = Skill.objects.create(name='python')
        call_command('seed_jobs', stdout=StringIO())
        self.assertEqual(Skill.objects.filter(name_key='python').count(), 1)
        self.assertTrue(python.jobs.exists())

    def test_creation_controls_only_on_recruiter_job_form(self):
        self.client.force_login(self.recruiter)
        self.assertContains(self.client.get('/jobs/new/'), 'data-create-url=')
        self.assertNotContains(self.client.get('/jobs/'), 'data-create-url=')
