import re
from html import unescape
from io import StringIO
from urllib.parse import parse_qs, urlparse

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Job, Skill


class JobRouteTests(TestCase):
    def test_job_search_is_public(self):
        response = self.client.get('/jobs/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Search jobs')


class SkillPickerTests(TestCase):
    def test_search_returns_only_matching_skills_and_excludes_selected(self):
        python = Skill.objects.create(name='Python')
        Skill.objects.create(name='Python testing')
        Skill.objects.create(name='Java')
        response = self.client.get('/jobs/skills/', {'q': ' PYTH ', 'selected': [python.pk]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['name'] for item in response.json()['results']], ['Python testing'])

    def test_suggestions_are_bounded_and_blank_search_returns_none(self):
        Skill.objects.bulk_create([Skill(name=f'Skill {i:02}') for i in range(30)])
        data = self.client.get('/jobs/skills/', {'q': 'skill'}).json()
        self.assertEqual(len(data['results']), 10)
        self.assertTrue(data['has_more'])
        self.assertEqual(self.client.get('/jobs/skills/').json()['results'], [])

    def test_suggestion_search_is_literal_and_unicode_aware(self):
        Skill.objects.create(name='C++')
        Skill.objects.create(name='Écriture')
        self.assertEqual(self.client.get('/jobs/skills/', {'q': '.*'}).json()['results'], [])
        self.assertEqual(self.client.get('/jobs/skills/', {'q': 'C++'}).json()['results'][0]['name'], 'C++')
        self.assertEqual(self.client.get('/jobs/skills/', {'q': 'ÉCR'}).json()['results'][0]['name'], 'Écriture')

    def test_selected_skills_render_as_chips_even_when_other_filters_are_invalid(self):
        skill = Skill.objects.create(name='Python')
        Skill.objects.create(name='Unselected skill')
        response = self.client.get('/jobs/', {'skills': [skill.pk], 'salary_min': '-1'})
        self.assertContains(response, 'aria-label="Remove Python"')
        self.assertContains(response, f'name="skills" value="{skill.pk}"')
        self.assertNotContains(response, 'Unselected skill')
        self.assertNotContains(response, 'type="checkbox"')


class JobSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.python = Skill.objects.create(name='Python')
        cls.sql = Skill.objects.create(name='SQL')
        cls.java = Skill.objects.create(name='Java')
        cls.remote = Job.objects.create(
            title='Software Engineer', company='Example One',
            description='Build useful software.', city='Atlanta', region='Georgia',
            country='United States', salary_min=80000, salary_max=120000,
            work_arrangement='remote', visa_sponsorship=True,
        )
        cls.remote.skills.set([cls.python, cls.sql])
        cls.onsite = Job.objects.create(
            title='Data Analyst', company='Example Two', city='Boston',
            region='Massachusetts', country='United States',
            salary_min=60000, salary_max=80000,
            work_arrangement='on_site', visa_sponsorship=False,
        )
        cls.onsite.skills.set([cls.python])
        cls.unknown = Job.objects.create(
            title='Junior Engineer', company='Example Three', city='Toronto',
            region='Ontario', country='Canada', work_arrangement='hybrid',
        )
        cls.unknown.skills.set([cls.java])
        cls.inactive = Job.objects.create(
            title='Closed Engineer', company='Example Four', city='Atlanta',
            country='United States', work_arrangement='remote', is_active=False,
            salary_min=90000, salary_max=130000, visa_sponsorship=True,
        )
        cls.inactive.skills.set([cls.python, cls.sql])

    def result_ids(self, params=None):
        response = self.client.get('/jobs/', params or {})
        self.assertEqual(response.status_code, 200)
        return {job.pk for job in response.context['page_obj']}

    def test_unfiltered_lists_active_jobs_including_unknown_values(self):
        self.assertEqual(self.result_ids(), {self.remote.pk, self.onsite.pk, self.unknown.pk})

    def test_title_partial_match_ignores_case_and_surrounding_spaces(self):
        self.assertEqual(self.result_ids({'title': '  ENGINEER  '}),
                         {self.remote.pk, self.unknown.pk})

    def test_accented_titles_and_locations_match_case_insensitively(self):
        job = Job.objects.create(title='Développeur', company='Example', city='Montréal',
                                 region='Québec', country='Canada', work_arrangement='remote')
        for params in [{'title': 'DÉVELOP'}, {'location': 'MONTRÉAL'}, {'location': 'QUÉBEC'}]:
            with self.subTest(params=params):
                self.assertEqual(self.result_ids(params), {job.pk})

    def test_search_punctuation_is_literal_not_a_pattern(self):
        job = Job.objects.create(title='C++ Engineer (R&D)', company='Example',
                                 city='Example [North]', country='US', work_arrangement='remote')
        self.assertEqual(self.result_ids({'title': 'C++'}), {job.pk})
        self.assertEqual(self.result_ids({'location': '[North]'}), {job.pk})
        self.assertEqual(self.result_ids({'title': '.*'}), set())

    def test_location_matches_each_component_and_applies_to_remote_jobs(self):
        for location, expected in [
            ('  aTLan  ', {self.remote.pk}), ('massach', {self.onsite.pk}),
            ('CANADA', {self.unknown.pk}), ('United States', {self.remote.pk, self.onsite.pk}),
        ]:
            with self.subTest(location=location):
                self.assertEqual(self.result_ids({'location': location}), expected)
        self.assertEqual(self.result_ids({'location': 'Boston', 'work_arrangement': 'remote'}), set())

    def test_all_selected_skills_are_required_without_duplicates(self):
        self.assertEqual(self.result_ids({'skills': [self.python.pk]}),
                         {self.remote.pk, self.onsite.pk})
        self.assertEqual(self.result_ids({'skills': [self.python.pk, self.sql.pk]}),
                         {self.remote.pk})
        self.assertEqual(self.result_ids({'skills': [self.python.pk, self.java.pk]}), set())

    def test_salary_uses_inclusive_overlap_and_excludes_unknown(self):
        for params, expected in [
            ({'salary_min': '100000'}, {self.remote.pk}),
            ({'salary_max': '70000'}, {self.onsite.pk}),
            ({'salary_min': '80000', 'salary_max': '80000'}, {self.remote.pk, self.onsite.pk}),
            ({'salary_min': '120000'}, {self.remote.pk}),
            ({'salary_min': '120001'}, set()),
            ({'salary_min': '0'}, {self.remote.pk, self.onsite.pk}),
            ({'salary_max': '0'}, set()),
        ]:
            with self.subTest(params=params):
                self.assertEqual(self.result_ids(params), expected)

    def test_work_arrangements(self):
        for value, job in [('remote', self.remote), ('on_site', self.onsite), ('hybrid', self.unknown)]:
            with self.subTest(value=value):
                self.assertEqual(self.result_ids({'work_arrangement': value}), {job.pk})

    def test_sponsorship_yes_and_no_exclude_unknown(self):
        self.assertEqual(self.result_ids({'visa_sponsorship': 'yes'}), {self.remote.pk})
        self.assertEqual(self.result_ids({'visa_sponsorship': 'no'}), {self.onsite.pk})

    def test_all_six_filters_combine_with_and(self):
        params = {'title': 'engineer', 'skills': [self.python.pk, self.sql.pk],
                  'location': 'Atlanta', 'salary_min': '100000', 'salary_max': '150000',
                  'work_arrangement': 'remote', 'visa_sponsorship': 'yes'}
        self.assertEqual(self.result_ids(params), {self.remote.pk})
        params['visa_sponsorship'] = 'no'
        self.assertEqual(self.result_ids(params), set())

    def test_invalid_search_displays_errors_without_unfiltered_results(self):
        for params, field in [
            ({'salary_min': '-1'}, 'salary_min'), ({'salary_max': 'nope'}, 'salary_max'),
            ({'salary_min': '100000', 'salary_max': '1'}, 'salary_max'),
            ({'salary_min': '1.5'}, 'salary_min'),
            ({'skills': ['999999']}, 'skills'), ({'work_arrangement': 'other'}, 'work_arrangement'),
            ({'visa_sponsorship': 'maybe'}, 'visa_sponsorship'),
        ]:
            with self.subTest(params=params):
                response = self.client.get('/jobs/', params)
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
                self.assertIsNone(response.context['page_obj'])
                self.assertNotContains(response, self.remote.title)
                self.assertContains(response, 'Please correct')

    def test_result_details_and_unknown_values_are_displayed(self):
        response = self.client.get('/jobs/')
        for text in ['Software Engineer', 'Example One', 'Atlanta', 'Python', 'SQL',
                     '$80,000', '$120,000', 'Remote', 'Sponsorship available',
                     'Sponsorship not available', 'Salary not listed', 'Sponsorship not specified']:
            self.assertContains(response, text)

    def test_empty_state(self):
        response = self.client.get('/jobs/', {'title': 'does-not-exist'})
        self.assertContains(response, 'No jobs match your filters')

    def test_job_content_is_escaped(self):
        self.remote.title = '<script>alert("bad")</script>'
        self.remote.save()
        response = self.client.get('/jobs/')
        self.assertNotContains(response, '<script>')
        self.assertContains(response, '&lt;script&gt;')


class JobPaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.skills = [Skill.objects.create(name=name) for name in ['C++', 'SQL']]
        cls.ids = []
        for index in range(12):
            job = Job.objects.create(title=f'C++ & SQL Engineer {index}', company='Example',
                                     country='United States', work_arrangement='remote')
            job.skills.set(cls.skills)
            cls.ids.append(job.pk)
        # Force a tie to verify that pagination has a deterministic tie-breaker.
        Job.objects.update(created_at=Job.objects.first().created_at)

    def test_ten_results_per_page_with_stable_newest_first_order(self):
        response = self.client.get('/jobs/')
        self.assertEqual([job.pk for job in response.context['page_obj']], self.ids[::-1][:10])
        second = self.client.get('/jobs/', {'page': 2})
        self.assertEqual([job.pk for job in second.context['page_obj']], self.ids[::-1][10:])
        self.assertEqual(response.context['page_obj'].paginator.count, 12)

    def test_pagination_preserves_repeated_skills_and_special_characters(self):
        params = {'title': 'C++ & SQL', 'skills': [skill.pk for skill in self.skills]}
        response = self.client.get('/jobs/', params)
        links = re.findall(r'href="([^"]+)"', response.content.decode())
        next_link = next(unescape(link) for link in links if 'page=2' in link)
        query = parse_qs(urlparse(next_link).query)
        self.assertEqual(query['skills'], [str(skill.pk) for skill in self.skills])
        self.assertEqual(query['title'], ['C++ & SQL'])
        second = self.client.get('/jobs/' + next_link)
        self.assertEqual(len(second.context['page_obj']), 2)
        self.assertEqual(list(second.context['form']['skills'].value()), query['skills'])

    def test_invalid_page_does_not_crash(self):
        for value in ['bad', '-1', '9999']:
            with self.subTest(value=value):
                self.assertEqual(self.client.get('/jobs/', {'page': value}).status_code, 200)


class JobModelTests(TestCase):
    def test_salary_validation_rejects_negative_reversed_and_partial_ranges(self):
        for minimum, maximum in [(-1, 100), (200, 100), (100, None), (None, 100)]:
            with self.subTest(minimum=minimum, maximum=maximum):
                job = Job(title='Engineer', company='Example', country='US',
                          work_arrangement='remote', salary_min=minimum, salary_max=maximum)
                with self.assertRaises(ValidationError):
                    job.full_clean()

    def test_database_enforces_salary_integrity_even_without_form_validation(self):
        for minimum, maximum in [(-1, 100), (200, 100), (100, None), (None, 100)]:
            with self.subTest(minimum=minimum, maximum=maximum):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Job.objects.create(title='Engineer', company='Example',
                                       salary_min=minimum, salary_max=maximum)


class SeedJobsTests(TestCase):
    def test_seed_is_repeatable_and_preserves_unrelated_jobs(self):
        original = Job.objects.create(title='Real job', company='Real company')
        output = StringIO()
        call_command('seed_jobs', stdout=output)
        count = Job.objects.count()
        self.assertGreater(count, 11)
        self.assertTrue(Job.objects.filter(skills__isnull=False).exists())
        call_command('seed_jobs', stdout=output)
        self.assertEqual(Job.objects.count(), count)
        original.refresh_from_db()
        self.assertEqual(original.title, 'Real job')
        for job in Job.objects.exclude(pk=original.pk):
            job.full_clean()
