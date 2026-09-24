from django.core.management.base import BaseCommand
from django.db import transaction

from jobs.models import Job, Skill
from jobs.skill_names import skill_name_key


# Every company is explicitly marked as fictional. Title/company identify each
# demo listing so repeating this command creates no duplicates.
DEMO_JOBS = [
    ('Junior Software Engineer', 'Demo Acorn (fictional)', 'Atlanta', 'Georgia',
     75000, 100000, 'remote', True, ['Python', 'SQL']),
    ('Data Analyst', 'Demo Birch (fictional)', 'Boston', 'Massachusetts',
     60000, 80000, 'on_site', False, ['Python', 'SQL', 'Excel']),
    ('Frontend Developer', 'Demo Cedar (fictional)', 'New York', 'New York',
     80000, 110000, 'hybrid', True, ['JavaScript', 'HTML', 'CSS']),
    ('Backend Engineer', 'Demo Elm (fictional)', 'Atlanta', 'Georgia',
     85000, 120000, 'on_site', False, ['Java', 'SQL']),
    ('QA Engineer', 'Demo Fir (fictional)', 'Austin', 'Texas',
     65000, 90000, 'remote', None, ['Python', 'Testing']),
    ('Product Designer', 'Demo Maple (fictional)', 'Seattle', 'Washington',
     None, None, 'hybrid', False, ['Figma']),
    ('Data Engineer', 'Demo Oak (fictional)', 'Chicago', 'Illinois',
     90000, 125000, 'remote', True, ['Python', 'SQL']),
    ('IT Support Associate', 'Demo Pine (fictional)', 'Atlanta', 'Georgia',
     45000, 60000, 'on_site', False, ['Troubleshooting']),
    ('Full Stack Developer', 'Demo Spruce (fictional)', 'Denver', 'Colorado',
     80000, 115000, 'hybrid', True, ['Python', 'JavaScript', 'SQL']),
    ('Software Engineering Intern', 'Demo Willow (fictional)', 'Boston', 'Massachusetts',
     None, None, 'on_site', None, ['Java', 'Testing']),
    ('Junior Python Developer', 'Demo Ash (fictional)', 'Raleigh', 'North Carolina',
     70000, 95000, 'remote', False, ['Python']),
    ('Business Analyst', 'Demo Aspen (fictional)', 'New York', 'New York',
     65000, 85000, 'hybrid', None, ['SQL', 'Excel']),
]


class Command(BaseCommand):
    help = 'Load fictional demonstration jobs. Safe to run repeatedly.'

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        for title, company, city, region, minimum, maximum, arrangement, sponsorship, names in DEMO_JOBS:
            job, created = Job.objects.get_or_create(
                title=title, company=company,
                defaults={
                    'description': 'Fictional listing for demonstrating job search. This is not a real vacancy.',
                    'city': city, 'region': region, 'country': 'United States',
                    'salary_min': minimum, 'salary_max': maximum,
                    'work_arrangement': arrangement, 'visa_sponsorship': sponsorship,
                },
            )
            if created:
                job.skills.set([
                    Skill.objects.get_or_create(name_key=skill_name_key(name), defaults={'name': name})[0]
                    for name in names
                ])
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f'Created {created_count} fictional demo jobs.'))
