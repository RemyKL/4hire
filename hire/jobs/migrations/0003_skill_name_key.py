import unicodedata

from django.db import migrations, models


def normalize_catalog(apps, schema_editor):
    Skill = apps.get_model('jobs', 'Skill')
    Job = apps.get_model('jobs', 'Job')
    links = Job.skills.through
    alias = schema_editor.connection.alias
    groups = {}
    for skill in Skill.objects.using(alias).order_by('pk'):
        name = ' '.join(unicodedata.normalize('NFC', skill.name).split())
        if not name:
            raise ValueError('Remove blank catalog skill names before migrating.')
        groups.setdefault(name.casefold(), []).append((skill, name))
    for key, entries in groups.items():
        keeper, name = entries[0]
        for duplicate, _ in entries[1:]:
            for job_id in links.objects.using(alias).filter(skill_id=duplicate.pk).values_list('job_id', flat=True):
                links.objects.using(alias).get_or_create(job_id=job_id, skill_id=keeper.pk)
            duplicate.delete(using=alias)
        Skill.objects.using(alias).filter(pk=keeper.pk).update(name=name, name_key=key)


class Migration(migrations.Migration):
    dependencies = [('jobs', '0002_job_posted_by_job_updated_at')]
    operations = [
        migrations.AddField(
            model_name='skill', name='name_key',
            field=models.CharField(max_length=240, null=True, unique=True, editable=False, blank=True),
        ),
        migrations.RunPython(normalize_catalog, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='skill', name='name_key',
            field=models.CharField(max_length=240, unique=True, editable=False, blank=True),
        ),
    ]
