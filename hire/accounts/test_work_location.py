from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import RecruiterProfile, UserRole


class WorkLocationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='recruiter')
        UserRole.objects.create(user=self.user, role='recruiter')
        self.profile = RecruiterProfile.objects.create(user=self.user, company='Example', job_title='Recruiter')
        self.client.force_login(self.user)
        self.place = {'formatted':'123 Office Street, Atlanta', 'city':'Atlanta', 'region':'Georgia',
                      'country':'United States', 'lat':33.75, 'lon':-84.39, 'bounds':None}

    def save_work_location(self):
        with patch('accounts.location_views.lookup', return_value=[dict(self.place)]):
            response = self.client.post('/profile/work-location/', {'action':'lookup','mode':'address','query':'Office address'})
        self.assertEqual(response.status_code,200)
        choice=response.context['choices'][0]['id']
        self.assertRedirects(self.client.post('/profile/work-location/', {'action':'confirm','choice':choice}),'/profile/')

    def test_work_location_persists_and_is_default_without_consent_checkbox(self):
        self.save_work_location()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.work_location['formatted'],self.place['formatted'])
        self.client.logout()
        self.client.force_login(self.user)
        result=self.client.get('/candidates/')
        self.assertEqual(result.context['origin']['lat'],33.75)
        self.assertIsNone(result.context['form'].cleaned_data['radius'])
        self.assertNotContains(self.client.get('/people/%s/' % self.user.pk),'123 Office Street')
        self.assertNotContains(self.client.get('/profile/work-location/'),'id_consent')

    def test_override_reset_and_remove_work_location(self):
        self.save_work_location()
        session=self.client.session
        session['candidate_search_origin']={'id':'override','lat':40,'lon':20,'formatted':'Other office'}
        session.save()
        self.assertEqual(self.client.get('/candidates/').context['origin']['id'],'override')
        self.client.post('/candidates/location/',{'action':'use_work'})
        self.assertNotEqual(self.client.get('/candidates/').context['origin']['id'],'override')
        self.client.post('/profile/work-location/',{'action':'clear'})
        self.profile.refresh_from_db()
        self.assertIsNone(self.profile.work_location)
        self.assertIsNone(self.client.get('/candidates/').context['origin'])

    def test_work_location_requires_recruiter_and_exact_address(self):
        self.assertEqual(self.client.post('/profile/work-location/',{'action':'lookup','mode':'city','query':'Atlanta'}).status_code,200)
        self.profile.refresh_from_db()
        self.assertIsNone(self.profile.work_location)
        UserRole.objects.filter(user=self.user).update(role='job_seeker')
        self.assertEqual(self.client.get('/profile/work-location/').status_code,403)

    def test_expired_and_invalid_confirmation_leave_usable_address_form(self):
        response=self.client.post('/profile/work-location/',{'action':'confirm','choice':'expired'})
        self.assertEqual(response.context['form']['mode'].value(),'address')
        self.assertTrue(response.context['form']['mode'].is_hidden)
        with patch('accounts.location_views.lookup',return_value=[dict(self.place)]):
            self.client.post('/profile/work-location/',{'action':'lookup','mode':'address','query':'Office'})
        response=self.client.post('/profile/work-location/',{'action':'confirm','choice':'invalid'})
        self.assertTrue(response.context['form']['mode'].is_hidden)
        self.assertEqual(list(response.context['form'].fields['mode'].choices),[('address','Address')])

    def test_changing_search_center_and_reset_preserve_filters(self):
        from jobs.models import Skill
        from urllib.parse import urlparse, parse_qs
        skill=Skill.objects.create(name='Python')
        filters={'skills':[str(skill.pk)],'projects':'Dashboard','location':'Atlanta','radius':'10','center':'old'}
        start=self.client.get('/candidates/location/',filters)
        self.assertContains(start, 'href="/candidates/?skills=')
        self.assertIn('projects=Dashboard', start.context['return_query'])
        with patch('accounts.location_views.lookup',return_value=[dict(self.place)]):
            response=self.client.post('/candidates/location/',{'action':'lookup','mode':'address','query':'Office'})
        response=self.client.post('/candidates/location/',{'action':'confirm','choice':response.context['choices'][0]['id']})
        query=parse_qs(urlparse(response.url).query)
        self.assertEqual(query['skills'],[str(skill.pk)])
        self.assertEqual(query['radius'],['10'])
        self.assertEqual(query['projects'],['Dashboard'])
        self.assertNotIn('center',query)
        response=self.client.post('/candidates/location/',{**filters,'action':'use_work'})
        self.assertEqual(parse_qs(urlparse(response.url).query)['projects'],['Dashboard'])
