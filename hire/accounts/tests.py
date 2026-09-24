from django.contrib.auth import get_user_model
from django.test import TestCase

from jobs.models import Skill
from .models import JobSeekerProfile, UserRole


class ProfileSkillTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='skill-seeker')
        cls.recruiter = get_user_model().objects.create_user(username='skill-recruiter')
        UserRole.objects.create(user=cls.recruiter, role='recruiter')
        cls.python = Skill.objects.create(name='Python')
        cls.sql = Skill.objects.create(name='SQL')

    def data(self, **overrides):
        values = {'headline': 'Engineer', 'skills': [self.python.pk], 'education': 'College',
                  'work_experience': 'Projects', 'links': '', 'visible_to_recruiters': 'on'}
        values.update(overrides)
        return values

    def test_profile_saves_and_displays_catalog_skills(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.post('/profile/', self.data()), '/profile/location/')
        profile = JobSeekerProfile.objects.get(user=self.user)
        self.assertEqual(list(profile.skills.all()), [self.python])
        page = self.client.get('/profile/')
        self.assertContains(page, 'aria-label="Remove Python"')
        self.assertNotContains(page, 'data-create-url=')
        public = self.client.get(f'/people/{self.user.pk}/')
        self.assertContains(public, 'Python')
        self.assertNotContains(public, 'ManyRelatedManager')

    def test_profile_edits_replace_and_clear_skills(self):
        self.client.force_login(self.user)
        self.client.post('/profile/', self.data())
        self.client.post('/profile/', self.data(skills=[self.sql.pk]))
        profile = JobSeekerProfile.objects.get(user=self.user)
        self.assertEqual(list(profile.skills.all()), [self.sql])
        self.client.post('/profile/', self.data(skills=[]))
        self.assertFalse(profile.skills.exists())

    def test_invalid_profile_preserves_choices_without_mutation(self):
        self.client.force_login(self.user)
        self.client.post('/profile/', self.data())
        response = self.client.post('/profile/', self.data(headline='', skills=[self.sql.pk]))
        self.assertContains(response, 'aria-label="Remove SQL"')
        self.assertEqual(list(JobSeekerProfile.objects.get(user=self.user).skills.all()), [self.python])
        response = self.client.post('/profile/', self.data(skills=['999999']))
        self.assertIn('skills', response.context['form'].errors)

    def test_private_profile_remains_hidden_from_recruiters(self):
        self.client.force_login(self.user)
        self.client.post('/profile/', self.data(visible_to_recruiters=''))
        self.client.force_login(self.recruiter)
        self.assertEqual(self.client.get(f'/people/{self.user.pk}/').status_code, 404)

    def test_saved_address_is_visible_only_in_owners_profile_editor(self):
        JobSeekerProfile.objects.create(
            user=self.user, headline='Engineer', location_mode='address',
            location_choice_made=True, private_address='1105 Test Street',
            city='Atlanta', region='Georgia', country='United States',
            latitude=33.75, longitude=-84.39,
        )
        self.client.force_login(self.user)
        self.assertContains(self.client.get('/profile/'), '1105 Test Street')
        self.assertContains(self.client.get('/profile/'), 'Saved address (private)')
        self.assertNotContains(self.client.get(f'/people/{self.user.pk}/'), '1105 Test Street')
        self.client.force_login(self.recruiter)
        self.assertNotContains(self.client.get(f'/people/{self.user.pk}/'), '1105 Test Street')
        self.assertNotContains(self.client.get('/candidates/'), '1105 Test Street')
