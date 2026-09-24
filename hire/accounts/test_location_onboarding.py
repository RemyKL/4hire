from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import JobSeekerProfile


class LocationOnboardingTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='new-seeker')
        self.client.force_login(self.user)
        self.data={'headline':'Developer','education':'School','work_experience':'Projects'}

    def test_profile_creation_prompts_for_location_and_declining_stops_prompt(self):
        self.assertContains(self.client.get('/profile/'),'Save and choose location')
        self.assertRedirects(self.client.post('/profile/',self.data),'/profile/location/')
        p=JobSeekerProfile.objects.get(user=self.user)
        self.assertFalse(p.location_choice_made)
        self.assertContains(self.client.get('/profile/'),'Choose your location preference')
        self.assertRedirects(self.client.post('/profile/location/',{'action':'clear'}),'/profile/')
        p.refresh_from_db()
        self.assertTrue(p.location_choice_made)
        self.assertEqual(p.location_mode,'none')
        self.assertRedirects(self.client.post('/profile/',self.data),'/profile/')

    def test_failed_lookup_does_not_complete_choice_but_confirmation_does(self):
        from .geocoding import GeocodingError
        self.client.post('/profile/',self.data)
        with patch('accounts.location_views.lookup',side_effect=GeocodingError('No match')):
            self.client.post('/profile/location/',{'action':'lookup','mode':'address','query':'Test'})
        p=JobSeekerProfile.objects.get(user=self.user)
        self.assertFalse(p.location_choice_made)
        choice={'formatted':'Atlanta, Georgia, United States','city':'Atlanta','region':'Georgia',
                'country':'United States','lat':33.75,'lon':-84.39,'bounds':None}
        with patch('accounts.location_views.lookup',return_value=[choice]):
            response=self.client.post('/profile/location/',{'action':'lookup','mode':'city','query':'Atlanta'})
        self.client.post('/profile/location/',{'action':'confirm','choice':response.context['choices'][0]['id']})
        p.refresh_from_db()
        self.assertTrue(p.location_choice_made)
        self.assertEqual(p.location_mode,'city')
