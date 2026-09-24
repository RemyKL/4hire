from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class SharedSkillMigrationTests(TransactionTestCase):
    def test_migration_maps_skills_removes_archive_and_merges_duplicate_job_links(self):
        before = [('accounts', '0003_recruiterprofile'), ('jobs', '0002_job_posted_by_job_updated_at')]
        after = [('accounts', '0005_remove_jobseekerprofile_legacy_skills'), ('jobs', '0003_skill_name_key')]
        executor = MigrationExecutor(connection)
        executor.migrate(before)
        old = executor.loader.project_state(before).apps
        try:
            user = old.get_model('auth', 'User').objects.create(username='migration-user')
            Skill = old.get_model('jobs', 'Skill')
            first = Skill.objects.create(name='Python ')
            duplicate = Skill.objects.create(name='PYTHON')
            Skill.objects.create(name='SQL')
            job = old.get_model('jobs', 'Job').objects.create(title='Engineer', company='Example')
            job.skills.add(duplicate)
            raw = ' python, SQL; Unrecognized prose\nPYTHON'
            profile = old.get_model('accounts', 'JobSeekerProfile').objects.create(
                user=user, headline='Engineer', education='College', work_experience='Projects', skills=raw,
            )
            executor = MigrationExecutor(connection)
            executor.migrate(after)
            new = executor.loader.project_state(after).apps
            migrated = new.get_model('accounts', 'JobSeekerProfile').objects.get(pk=profile.pk)
            self.assertNotIn('legacy_skills', [field.name for field in migrated._meta.fields])
            self.assertEqual(set(migrated.skills.values_list('name', flat=True)), {'Python', 'SQL'})
            self.assertEqual(new.get_model('jobs', 'Skill').objects.count(), 2)
            self.assertEqual(list(new.get_model('jobs', 'Job').objects.get(pk=job.pk).skills.values_list('pk', flat=True)), [first.pk])
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
