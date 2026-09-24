import re
import unicodedata

from django.db import migrations, models


def link_known_skills(apps, schema_editor):
    Profile = apps.get_model('accounts', 'JobSeekerProfile')
    Skill = apps.get_model('jobs', 'Skill')
    alias = schema_editor.connection.alias
    known = dict(Skill.objects.using(alias).values_list('name_key', 'pk'))
    links = Profile.skills.through
    for profile in Profile.objects.using(alias).all().iterator():
        # Do not guess arbitrary prose or create catalog entries from seeker text.
        # The complete original text remains available in legacy_skills.
        for token in re.split(r'[,;\n\r]+', profile.legacy_skills):
            key = ' '.join(unicodedata.normalize('NFC', token).split()).casefold()
            if key in known:
                links.objects.using(alias).get_or_create(jobseekerprofile_id=profile.pk, skill_id=known[key])


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0003_recruiterprofile'),
        ('jobs', '0003_skill_name_key'),
    ]
    operations = [
        migrations.RenameField(model_name='jobseekerprofile', old_name='skills', new_name='legacy_skills'),
        migrations.AlterField(
            model_name='jobseekerprofile', name='legacy_skills',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='jobseekerprofile', name='skills',
            field=models.ManyToManyField(blank=True, related_name='profiles', to='jobs.skill'),
        ),
        migrations.RunPython(link_known_skills, migrations.RunPython.noop),
    ]
