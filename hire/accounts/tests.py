from django.contrib.auth import get_user_model
from django.test import TestCase

from jobs.models import Skill
from .models import JobSeekerProfile, SavedSearch, UserRole


class SavedSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username='recruiter')
        cls.other_recruiter = User.objects.create_user(username='other_recruiter')
        for user in [cls.recruiter, cls.other_recruiter]:
            UserRole.objects.create(user=user, role=UserRole.Role.RECRUITER)
        cls.python = Skill.objects.create(name='Python')
        cls.alice = cls.make_candidate('alice', 'Atlanta')
        cls.bob = cls.make_candidate('bob', 'Boston')

    @classmethod
    def make_candidate(cls, username, city, skills=None):
        user = get_user_model().objects.create_user(username=username)
        UserRole.objects.create(user=user, role=UserRole.Role.JOB_SEEKER)
        profile = JobSeekerProfile.objects.create(user=user, headline='Dev', city=city)
        profile.skills.set(skills if skills is not None else [cls.python])
        return user

    def save(self, city='Atlanta'):
        return self.client.post('/candidates/searches/save/',
                                {'name': 'Atlanta Python', 'city': city, 'skills': [self.python.id]})

    def test_saving_marks_current_matches_as_seen(self):
        self.client.force_login(self.recruiter)
        self.assertRedirects(self.save(), '/candidates/searches/', fetch_redirect_response=False)
        search = SavedSearch.objects.get()
        self.assertEqual(search.recruiter, self.recruiter)
        self.assertEqual(list(search.seen_candidates.all()), [self.alice])
        page = self.client.get('/candidates/searches/')
        self.assertContains(page, 'Atlanta Python')
        self.assertNotContains(page, 'new)')

    def test_new_matches_are_counted_and_cleared_by_running(self):
        self.client.force_login(self.recruiter)
        self.save()
        self.make_candidate('carol', 'Atlanta')
        self.make_candidate('dave', 'Atlanta', skills=[])  # missing the skill, not a match
        self.assertContains(self.client.get('/candidates/searches/'), 'Saved Searches (1 new)')

        search = SavedSearch.objects.get()
        response = self.client.get(f'/candidates/searches/{search.id}/')
        self.assertRedirects(response, f'/candidates/?city=Atlanta&region=&country=&projects=&skills={self.python.id}',
                             fetch_redirect_response=False)
        results = self.client.get(response.url)
        self.assertContains(results, 'carol')
        self.assertNotContains(results, 'dave')
        self.assertNotContains(self.client.get('/candidates/searches/'), 'new)')

    def test_name_is_required(self):
        self.client.force_login(self.recruiter)
        self.client.post('/candidates/searches/save/', {'name': ' ', 'city': 'Atlanta'})
        self.assertFalse(SavedSearch.objects.exists())

    def test_recruiters_only_see_their_own_searches(self):
        self.client.force_login(self.recruiter)
        self.save()
        search = SavedSearch.objects.get()
        self.client.force_login(self.other_recruiter)
        self.assertNotContains(self.client.get('/candidates/searches/'), '<h2>Atlanta Python')
        self.assertEqual(self.client.get(f'/candidates/searches/{search.id}/').status_code, 404)
        self.assertEqual(self.client.post(f'/candidates/searches/{search.id}/delete/').status_code, 404)
        self.client.force_login(self.recruiter)
        self.client.post(f'/candidates/searches/{search.id}/delete/')
        self.assertFalse(SavedSearch.objects.exists())

    def test_job_seekers_cannot_save_searches(self):
        self.client.force_login(self.alice)
        self.save()
        self.assertFalse(SavedSearch.objects.exists())
