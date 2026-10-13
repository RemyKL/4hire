from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0008_jobseekerprofile_zip_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="jobseekerprofile",
            name="address",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
    ]
