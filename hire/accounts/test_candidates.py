from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import JobSeekerProfile, UserRole


class CandidateAccessTests(TestCase):
    def test_search_requires_recruiter_and_respects_privacy(self):
        seeker = get_user_model().objects.create_user(username='candidate')
        recruiter = get_user_model().objects.create_user(username='recruiter')
        UserRole.objects.create(user=recruiter, role='recruiter')
        JobSeekerProfile.objects.create(user=seeker, headline='Hidden headline',
                                       visible_to_recruiters=False)
        self.assertEqual(self.client.get('/candidates/').status_code, 302)
        self.client.force_login(seeker)
        self.assertEqual(self.client.get('/candidates/').status_code, 403)
        self.client.force_login(recruiter)
        response = self.client.get('/candidates/')
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Hidden headline')

    def test_projects_and_all_skills_filter_without_duplicate_candidates(self):
        from django.apps import apps
        from jobs.models import Skill
        Project = apps.get_model('accounts', 'Project')
        recruiter = get_user_model().objects.create_user(username='r')
        UserRole.objects.create(user=recruiter, role='recruiter')
        candidate = get_user_model().objects.create_user(username='match')
        p = JobSeekerProfile.objects.create(user=candidate, headline='Developer')
        a, b = Skill.objects.create(name='Python'), Skill.objects.create(name='SQL')
        p.skills.add(a, b)
        Project.objects.create(profile=p, title='Dashboard', description='Data')
        Project.objects.create(profile=p, title='Dashboard two', description='Data')
        self.client.force_login(recruiter)
        result = self.client.get('/candidates/', {'skills': [a.pk, b.pk], 'projects': 'dashboard'})
        self.assertEqual(result.context['page_obj'].paginator.count, 1)
        p.skills.remove(b)
        self.assertEqual(self.client.get('/candidates/', {'skills': [a.pk, b.pk]}).context['page_obj'].paginator.count, 0)

    def test_radius_separates_city_candidates_and_never_exposes_addresses(self):
        recruiter = get_user_model().objects.create_user(username='r')
        UserRole.objects.create(user=recruiter, role='recruiter')
        for name, mode, lat in [('near', 'address', 33.75), ('far', 'address', 40), ('approx', 'city', 33.76), ('unknown', 'none', None)]:
            user = get_user_model().objects.create_user(username=name)
            JobSeekerProfile.objects.create(user=user, headline=name, location_mode=mode,
                latitude=lat, longitude=-84.39 if lat else None,
                city='Atlanta' if lat else '', private_address='SECRET ADDRESS' if mode == 'address' else '')
        self.client.force_login(recruiter)
        session = self.client.session
        session['candidate_search_origin'] = {'id': 'test-center', 'lat': 33.75, 'lon': -84.39, 'formatted': 'Atlanta'}
        session.save()
        response = self.client.get('/candidates/', {'radius': 10, 'center': 'test-center'})
        self.assertEqual([p.user.username for p in response.context['page_obj']], ['near'])
        self.assertEqual([p.user.username for p in response.context['city_page']], ['approx'])
        self.assertNotContains(response, 'SECRET ADDRESS')
        self.assertNotContains(response, '-84.39')
        self.assertNotContains(self.client.get('/people/2/'), 'SECRET ADDRESS')

    def test_no_location_choice_clears_precise_data(self):
        user = get_user_model().objects.create_user(username='owner')
        p = JobSeekerProfile.objects.create(user=user, location_mode='address',
            private_address='Private', latitude=33.75, longitude=-84.39, city='Atlanta')
        self.client.force_login(user)
        self.assertRedirects(self.client.post('/profile/location/', {'action': 'clear'}), '/profile/')
        p.refresh_from_db()
        self.assertEqual(p.location_mode, 'none')
        self.assertEqual(p.private_address, '')
        self.assertIsNone(p.latitude)
        self.assertEqual(p.city, '')


class LocationFlowTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.user = get_user_model().objects.create_user(username='owner')
        self.profile = JobSeekerProfile.objects.create(user=self.user, headline='Original')
        self.client.force_login(self.user)
        self.place = {'formatted':'123 Example Street, Atlanta', 'city':'Atlanta',
                      'region':'Georgia', 'country':'United States', 'lat':33.75,
                      'lon':-84.39, 'bounds':None}

    def lookup(self, mode='address'):
        from unittest.mock import patch
        with patch('accounts.location_views.lookup', return_value=[dict(self.place)]):
            return self.client.post('/profile/location/', {'action':'lookup', 'mode':mode,
                                                         'query':'123 Example Street', 'consent':'on'})

    def test_location_requires_confirmation_and_ignores_forged_coordinates(self):
        response = self.lookup()
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location_mode, 'none')
        choice = response.context['choices'][0]['id']
        self.client.post('/profile/location/', {'action':'confirm', 'choice':choice, 'lat':'0', 'mode':'city'})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location_mode, 'address')
        self.assertEqual(self.profile.latitude, 33.75)
        self.assertEqual(self.profile.private_address, self.place['formatted'])
        self.assertContains(self.client.post('/profile/location/', {'action':'confirm', 'choice':choice}), 'expired')

    def test_confirmation_is_session_bound_and_expires(self):
        from django.test import Client
        from django.core.cache import cache
        choice = self.lookup().context['choices'][0]['id']
        other = Client()
        other.force_login(self.user)
        self.assertContains(other.post('/profile/location/', {'action':'confirm', 'choice':choice}), 'expired')
        cache.clear()
        self.assertContains(self.client.post('/profile/location/', {'action':'confirm', 'choice':choice}), 'expired')
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location_mode, 'none')

    def test_changing_to_city_removes_address_and_replaces_point(self):
        self.profile.location_mode='address'
        self.profile.private_address='Private house'
        self.profile.latitude=40
        self.profile.longitude=20
        self.profile.save()
        self.place.update(formatted='Atlanta, Georgia, United States', bounds=[-84.5,33.6,-84.2,33.9])
        choice = self.lookup('city').context['choices'][0]['id']
        self.client.post('/profile/location/', {'action':'confirm','choice':choice})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location_mode, 'city')
        self.assertEqual(self.profile.private_address, '')
        self.assertEqual(self.profile.latitude, 33.75)
        self.assertEqual(self.profile.location_bounds, self.place['bounds'])

    def test_lookup_failure_keeps_existing_location_without_checkbox(self):
        from unittest.mock import patch
        from .geocoding import GeocodingError
        self.profile.city='Saved city'
        self.profile.save()
        with patch('accounts.location_views.lookup', side_effect=GeocodingError('Cannot match address')) as mock:
            response = self.client.post('/profile/location/', {'action':'lookup','mode':'address','query':'test'})
            self.assertContains(response, 'Cannot match address')
            self.assertEqual(mock.call_count, 1)
            response = self.client.post('/profile/location/', {'action':'lookup','mode':'address','query':'test','consent':'on'})
            self.assertContains(response, 'Cannot match address')
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.city,'Saved city')

    def test_csrf_protects_location_changes_and_lookups(self):
        from django.test import Client
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post('/profile/location/', {'action':'clear'}).status_code,403)

    def test_search_center_is_recruiter_only_and_does_not_modify_profile(self):
        from unittest.mock import patch
        self.assertEqual(self.client.get('/candidates/location/').status_code,403)
        UserRole.objects.create(user=self.user,role='recruiter')
        with patch('accounts.location_views.lookup',return_value=[self.place]):
            response=self.client.post('/candidates/location/', {'action':'lookup','mode':'address','query':'Test','consent':'on'})
        choice=response.context['choices'][0]['id']
        self.client.post('/candidates/location/', {'action':'confirm','choice':choice})
        self.assertEqual(self.client.session['candidate_search_origin']['lat'],33.75)
        self.profile.refresh_from_db()
        self.assertIsNone(self.profile.latitude)
        self.assertContains(self.client.get('/candidates/', {'radius':5,'center':'wrong'}),'expired or changed')

    def test_invalid_replacement_lookup_invalidates_old_confirmation(self):
        choice = self.lookup().context['choices'][0]['id']
        self.client.post('/profile/location/', {'action':'lookup','mode':'city','query':''})
        self.assertContains(self.client.post('/profile/location/', {'action':'confirm','choice':choice}), 'expired')
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.location_mode, 'none')

    def test_provider_calls_are_throttled(self):
        from unittest.mock import patch
        with patch('accounts.location_views.lookup', return_value=[self.place]) as mock:
            for _ in range(11):
                result=self.client.post('/profile/location/', {'action':'lookup','mode':'address','query':'Test','consent':'on'})
        self.assertEqual(mock.call_count,10)
        self.assertContains(result,'Too many lookups')


class ProjectEditingTests(TestCase):
    def setUp(self):
        from .models import Project
        self.user=get_user_model().objects.create_user(username='owner')
        self.profile=JobSeekerProfile.objects.create(user=self.user,headline='Original',location_choice_made=True)
        self.project=Project.objects.create(profile=self.profile,title='Old',description='Old description')
        self.client.force_login(self.user)

    def data(self, **changes):
        result={'headline':'Updated', 'education':'School', 'work_experience':'Work',
                'projects-TOTAL_FORMS':'1','projects-INITIAL_FORMS':'1',
                'projects-0-id':str(self.project.pk),'projects-0-title':'New project',
                'projects-0-description':'Dashboard','projects-0-url':'https://example.com'}
        result.update(changes)
        return result

    def test_project_edit_and_removal(self):
        self.assertRedirects(self.client.post('/profile/',self.data()),'/profile/')
        self.project.refresh_from_db()
        self.assertEqual(self.project.title,'New project')
        self.client.post('/profile/',self.data(**{'projects-0-DELETE':'on'}))
        self.assertFalse(self.profile.projects.exists())

    def test_project_validation_does_not_partially_save_profile(self):
        response=self.client.post('/profile/',self.data(**{'projects-0-description':''}))
        self.assertEqual(response.status_code,200)
        self.profile.refresh_from_db()
        self.project.refresh_from_db()
        self.assertEqual(self.profile.headline,'Original')
        self.assertEqual(self.project.title,'Old')

    def test_cannot_edit_someone_elses_project(self):
        from .models import Project
        other=get_user_model().objects.create_user(username='other')
        p=JobSeekerProfile.objects.create(user=other)
        project=Project.objects.create(profile=p,title='Other project',description='Keep')
        response=self.client.post('/profile/',self.data(**{'projects-0-id':str(project.pk)}))
        self.assertEqual(response.status_code,200)
        project.refresh_from_db()
        self.assertEqual(project.title,'Other project')
        self.assertEqual(self.profile.projects.count(),1)
        self.assertContains(response,'own projects')


class RadiusMathTests(TestCase):
    def test_distances_and_bounds_including_dateline(self):
        from .selectors import distance_miles, distance_to_bounds
        self.assertAlmostEqual(distance_miles(0,0,0,1),69.0934,places=3)
        self.assertEqual(distance_miles(0,0,0,0),0)
        self.assertAlmostEqual(distance_to_bounds(0,0,[-1,-1,1,1]),0)
        self.assertAlmostEqual(distance_to_bounds(0,180,[179,-1,-179,1]),0)
        self.assertAlmostEqual(distance_to_bounds(0,0,[1,-1,2,1]),69.0934,places=3)

    def test_city_bounds_overlap_even_if_city_center_outside_radius(self):
        from .selectors import radius_candidates
        user=get_user_model().objects.create_user(username='edge')
        p=JobSeekerProfile.objects.create(user=user,location_mode='city',latitude=0,longitude=2,
                                         location_bounds=[0,-1,3,1])
        matches, cities=radius_candidates(JobSeekerProfile.objects.all(),{'lat':0,'lon':0},1)
        self.assertEqual(matches,[])
        self.assertEqual(cities,[p])


class CandidatePaginationTests(TestCase):
    def test_filters_privacy_pagination_and_invalid_input(self):
        from .models import Project
        from jobs.models import Skill
        recruiter=get_user_model().objects.create_user(username='recruiter')
        UserRole.objects.create(user=recruiter,role='recruiter')
        skill=Skill.objects.create(name='Python')
        for i in range(13):
            u=get_user_model().objects.create_user(username=f'candidate{i:02}',is_active=i!=12)
            p=JobSeekerProfile.objects.create(user=u,headline='Developer',city='Atlanta',
                    location_mode='city',latitude=33.75,longitude=-84.39,visible_to_recruiters=i!=11)
            p.skills.add(skill)
            Project.objects.create(profile=p,title='Dashboard',description='Data analysis')
        # A recruiter with a leftover seeker profile must not appear.
        rp=JobSeekerProfile.objects.create(user=recruiter,city='Atlanta',location_mode='city')
        rp.skills.add(skill)
        Project.objects.create(profile=rp,title='Dashboard',description='Data')
        self.client.force_login(recruiter)
        filters={'skills':[skill.pk],'projects':'dashboard','location':'atlanta','page':2}
        response=self.client.get('/candidates/',filters)
        self.assertEqual(response.context['page_obj'].paginator.count,11)
        self.assertEqual(len(response.context['page_obj']),1)
        self.assertIn('location=atlanta',response.context['filter_query'])
        self.assertIn(f'skills={skill.pk}',response.context['filter_query'])
        invalid=self.client.get('/candidates/',{'skills':'999999','radius':-1})
        self.assertIsNone(invalid.context['page_obj'])
        self.assertContains(invalid,'valid choice')
        self.assertContains(invalid,'greater than or equal to 1')
        self.assertContains(self.client.get('/candidates/',{'radius':5}),'Choose and confirm')

    def test_city_section_has_independent_pagination(self):
        recruiter=get_user_model().objects.create_user(username='recruiter')
        UserRole.objects.create(user=recruiter,role='recruiter')
        for i in range(11):
            u=get_user_model().objects.create_user(username=f'city{i:02}')
            JobSeekerProfile.objects.create(user=u,location_mode='city',latitude=0,longitude=0,city='City')
        self.client.force_login(recruiter)
        session=self.client.session
        session['candidate_search_origin']={'id':'center','lat':0,'lon':0,'formatted':'Origin'}
        session.save()
        result=self.client.get('/candidates/',{'radius':10,'city_page':2})
        self.assertEqual(result.context['page_obj'].paginator.count,0)
        self.assertEqual(result.context['city_page'].paginator.count,11)
        self.assertEqual(result.context['city_page'].number,2)


class CandidateEdgeCaseTests(TestCase):
    def setUp(self):
        self.recruiter=get_user_model().objects.create_user(username='edge-recruiter')
        UserRole.objects.create(user=self.recruiter,role='recruiter')
        self.client.force_login(self.recruiter)

    def test_radius_boundary_included_and_hidden_city_candidates_excluded(self):
        from .selectors import radius_candidates, candidate_queryset, distance_miles
        user=get_user_model().objects.create_user(username='boundary')
        p=JobSeekerProfile.objects.create(user=user,location_mode='address',latitude=0,longitude=1)
        hidden=get_user_model().objects.create_user(username='hidden-city')
        JobSeekerProfile.objects.create(user=hidden,location_mode='city',latitude=0,longitude=0,visible_to_recruiters=False)
        distance=distance_miles(0,0,0,1)
        matches,cities=radius_candidates(candidate_queryset({}),{'lat':0,'lon':0},distance)
        self.assertEqual(matches,[p])
        self.assertEqual(cities,[])
        matches,_=radius_candidates(candidate_queryset({}),{'lat':0,'lon':0},distance-0.001)
        self.assertEqual(matches,[])

    def test_invalid_page_does_not_crash_and_project_search_is_literal(self):
        from .models import Project
        u=get_user_model().objects.create_user(username='literal')
        p=JobSeekerProfile.objects.create(user=u,headline='<script>alert(1)</script>')
        Project.objects.create(profile=p,title='C++ [demo]',description='Test')
        response=self.client.get('/candidates/',{'projects':'C++ [demo]','page':'not-a-page'})
        self.assertEqual(response.context['page_obj'].paginator.count,1)
        self.assertNotContains(response,'<script>alert(1)</script>')
        self.assertContains(response,'&lt;script&gt;')

    def test_text_location_does_not_search_private_street_address(self):
        u=get_user_model().objects.create_user(username='private-address')
        JobSeekerProfile.objects.create(user=u,location_mode='address',city='Atlanta',
                                       private_address='Private Street 123',latitude=33.75,longitude=-84.39)
        response=self.client.get('/candidates/',{'location':'Private Street'})
        self.assertEqual(response.context['page_obj'].paginator.count,0)
        response=self.client.get('/candidates/',{'location':'ATLANTA'})
        self.assertEqual(response.context['page_obj'].paginator.count,1)
        self.assertNotContains(response,'Private Street')

    def test_project_limit_and_unsafe_url_do_not_save_partial_profile(self):
        from .models import Project
        u=get_user_model().objects.create_user(username='project-limit')
        p=JobSeekerProfile.objects.create(user=u,headline='Keep',location_choice_made=True)
        self.client.force_login(u)
        data={'headline':'Changed','education':'School','work_experience':'Work',
              'projects-TOTAL_FORMS':'21','projects-INITIAL_FORMS':'0'}
        for i in range(21):
            data.update({f'projects-{i}-title':f'Project {i}',f'projects-{i}-description':'Description'})
        response=self.client.post('/profile/',data)
        self.assertContains(response,'at most 20 forms')
        p.refresh_from_db()
        self.assertEqual(p.headline,'Keep')
        self.assertEqual(Project.objects.filter(profile=p).count(),0)
        data.update({'projects-TOTAL_FORMS':'1','projects-0-url':'javascript:alert(1)'})
        response=self.client.post('/profile/',data)
        self.assertContains(response,'Enter a valid URL')
        self.assertEqual(Project.objects.filter(profile=p).count(),0)
