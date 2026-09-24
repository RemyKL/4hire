from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from accounts.models import RecruiterProfile, UserRole
from .models import Job, Skill


class RecruiterJobTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username='recruiter')
        cls.other = User.objects.create_user(username='other')
        cls.seeker = User.objects.create_user(username='seeker')
        cls.no_role = User.objects.create_user(username='legacy')
        for user in [cls.recruiter, cls.other]:
            UserRole.objects.create(user=user, role=UserRole.Role.RECRUITER)
        UserRole.objects.create(user=cls.seeker, role=UserRole.Role.JOB_SEEKER)
        cls.python = Skill.objects.create(name='Python')
        cls.sql = Skill.objects.create(name='SQL')

    def data(self, **overrides):
        values = {
            'title': 'Junior Engineer', 'company': 'Example Company',
            'description': 'Build and maintain web applications.',
            'city': 'Atlanta', 'region': 'Georgia', 'country': 'United States',
            'salary_min': '70000', 'salary_max': '90000',
            'work_arrangement': 'remote', 'visa_sponsorship': 'true',
            'skills': [str(self.python.pk)], 'is_active': 'on',
        }
        values.update(overrides)
        return values

    def create_job(self, owner=None, **overrides):
        job = Job.objects.create(
            posted_by=owner or self.recruiter, title='Owned Engineer', company='Example',
            description='Existing description', country='United States',
            work_arrangement='remote', **overrides,
        )
        job.skills.add(self.python)
        return job

    def test_anonymous_visitors_redirect_to_login(self):
        for path in ['/jobs/mine/', '/jobs/new/', '/jobs/123/edit/']:
            for method in ['get', 'post']:
                with self.subTest(path=path, method=method):
                    response = getattr(self.client, method)(path)
                    self.assertEqual(response.status_code, 302)
                    self.assertIn('/login/?next=', response.url)

    def test_non_recruiters_cannot_access_or_submit_management_pages(self):
        for user in [self.seeker, self.no_role]:
            self.client.force_login(user)
            for path in ['/jobs/mine/', '/jobs/new/', '/jobs/123/edit/']:
                for method in ['get', 'post']:
                    with self.subTest(user=user.username, path=path, method=method):
                        self.assertEqual(getattr(self.client, method)(path, self.data()).status_code, 403)
        self.assertEqual(Job.objects.count(), 0)

    def test_create_assigns_owner_saves_skills_and_publishes(self):
        self.client.force_login(self.recruiter)
        response = self.client.post('/jobs/new/', self.data(posted_by=self.other.pk), follow=True)
        self.assertRedirects(response, '/jobs/mine/')
        job = Job.objects.get(title='Junior Engineer')
        self.assertEqual(job.posted_by, self.recruiter)
        self.assertEqual(list(job.skills.all()), [self.python])
        self.assertTrue(job.visa_sponsorship)
        self.assertContains(response, 'Job posted')
        self.client.logout()
        self.assertContains(self.client.get('/jobs/', {'title': 'Junior Engineer'}), 'Junior Engineer')

    def test_create_form_prefills_company_from_recruiter_profile(self):
        RecruiterProfile.objects.create(user=self.recruiter, company='Profile Company', job_title='Recruiter')
        self.client.force_login(self.recruiter)
        response = self.client.get('/jobs/new/')
        self.assertEqual(response.context['form']['company'].value(), 'Profile Company')
        self.assertTrue(response.context['form']['is_active'].value())

    def test_invalid_create_preserves_skills_and_does_not_save(self):
        self.client.force_login(self.recruiter)
        for changes, field in [({'description': ''}, 'description'),
                               ({'salary_min': '-1'}, 'salary_min'),
                               ({'salary_min': '100000'}, 'salary_max'),
                               ({'skills': ['999999']}, 'skills')]:
            with self.subTest(changes=changes):
                response = self.client.post('/jobs/new/', self.data(**changes))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
                if field != 'skills':
                    self.assertContains(response, 'aria-label="Remove Python"')
        self.assertFalse(Job.objects.exists())

    def test_edit_prefills_and_replaces_skills_without_changing_owner_or_created_time(self):
        job = self.create_job()
        created = job.created_at
        updated = job.updated_at
        self.client.force_login(self.recruiter)
        response = self.client.get(f'/jobs/{job.pk}/edit/')
        self.assertEqual(response.context['form']['title'].value(), 'Owned Engineer')
        self.assertContains(response, 'aria-label="Remove Python"')
        response = self.client.post(f'/jobs/{job.pk}/edit/', self.data(
            title='Updated Engineer', skills=[self.sql.pk], posted_by=self.other.pk,
            visa_sponsorship='false',
        ), follow=True)
        self.assertRedirects(response, '/jobs/mine/')
        job.refresh_from_db()
        self.assertEqual(job.title, 'Updated Engineer')
        self.assertEqual(job.posted_by, self.recruiter)
        self.assertEqual(job.created_at, created)
        self.assertGreater(job.updated_at, updated)
        self.assertFalse(job.visa_sponsorship)
        self.assertEqual(list(job.skills.all()), [self.sql])

    def test_recruiter_cannot_read_or_edit_another_owners_job(self):
        job = self.create_job(owner=self.other)
        self.client.force_login(self.recruiter)
        self.assertEqual(self.client.get(f'/jobs/{job.pk}/edit/').status_code, 404)
        self.assertEqual(self.client.post(f'/jobs/{job.pk}/edit/', self.data()).status_code, 404)
        job.refresh_from_db()
        self.assertEqual(job.title, 'Owned Engineer')
        job.posted_by = None
        job.save()
        self.assertEqual(self.client.post(f'/jobs/{job.pk}/edit/', self.data()).status_code, 404)

    def test_deactivating_hides_job_and_clearing_skills_is_saved(self):
        job = self.create_job()
        self.client.force_login(self.recruiter)
        self.client.post(f'/jobs/{job.pk}/edit/', self.data(is_active='', skills=[]))
        job.refresh_from_db()
        self.assertFalse(job.is_active)
        self.assertFalse(job.skills.exists())
        self.assertContains(self.client.get('/jobs/mine/'), 'Junior Engineer')
        self.assertContains(self.client.get('/jobs/mine/'), 'Inactive')
        self.client.logout()
        self.assertNotContains(self.client.get('/jobs/'), 'Junior Engineer')

    def test_invalid_edit_does_not_mutate_job(self):
        job = self.create_job()
        self.client.force_login(self.recruiter)
        response = self.client.post(f'/jobs/{job.pk}/edit/', self.data(title='', skills=[self.sql.pk]))
        self.assertEqual(response.status_code, 200)
        job.refresh_from_db()
        self.assertEqual(job.title, 'Owned Engineer')
        self.assertEqual(list(job.skills.all()), [self.python])
        self.assertContains(response, 'aria-label="Remove SQL"')

    def test_my_jobs_only_shows_owned_jobs_with_pagination(self):
        self.create_job(owner=self.other)
        for index in range(11):
            job = self.create_job(is_active=index % 2 == 0)
            job.title = f'My job {index}'
            job.save()
        self.client.force_login(self.recruiter)
        response = self.client.get('/jobs/mine/')
        self.assertEqual(response.context['page_obj'].paginator.count, 11)
        self.assertEqual(len(response.context['page_obj']), 10)
        self.assertNotContains(response, 'Owned Engineer')
        self.assertEqual(len(self.client.get('/jobs/mine/', {'page': 2}).context['page_obj']), 1)

    def test_csrf_is_required_for_saving(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.recruiter)
        self.assertEqual(client.post('/jobs/new/', self.data()).status_code, 403)
        self.assertFalse(Job.objects.exists())
