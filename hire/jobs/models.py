from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from .skill_names import normalize_skill_name, skill_name_key


class Skill(models.Model):
    name = models.CharField(max_length=80, unique=True)
    name_key = models.CharField(max_length=240, unique=True, editable=False, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        self._normalize_name()
        if Skill.objects.filter(name_key=self.name_key).exclude(pk=self.pk).exists():
            raise ValidationError({'name': 'A skill with this name already exists.'})

    def _normalize_name(self):
        self.name = normalize_skill_name(self.name)
        if not self.name or len(self.name) > 80:
            raise ValidationError({'name': 'Enter a skill name between 1 and 80 characters.'})
        self.name_key = skill_name_key(self.name)

    def save(self, *args, **kwargs):
        self._normalize_name()
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields']) | {'name', 'name_key'}
        super().save(*args, **kwargs)


class Job(models.Model):
    class WorkArrangement(models.TextChoices):
        REMOTE = 'remote', 'Remote'
        ON_SITE = 'on_site', 'On-site'
        HYBRID = 'hybrid', 'Hybrid'

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    region = models.CharField(max_length=120, blank=True)
    country = models.CharField(max_length=120)
    skills = models.ManyToManyField(Skill, related_name='jobs', blank=True)
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    work_arrangement = models.CharField(max_length=10, choices=WorkArrangement.choices)
    visa_sponsorship = models.BooleanField(null=True, blank=True, default=None)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='posted_jobs',
    )

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(salary_min__isnull=True, salary_max__isnull=True)
                    | Q(salary_min__isnull=False, salary_max__isnull=False,
                        salary_min__gte=0, salary_max__gte=F('salary_min'))
                ),
                name='jobs_valid_salary_range',
            ),
        ]

    def clean(self):
        super().clean()
        if (self.salary_min is None) != (self.salary_max is None):
            raise ValidationError('Provide both salary amounts, or leave both blank.')
        if self.salary_min is not None and self.salary_max is not None:
            if self.salary_max < self.salary_min:
                raise ValidationError({'salary_max': 'Maximum salary must be at least the minimum.'})

    @property
    def location(self):
        return ', '.join(part for part in [self.city, self.region, self.country] if part)

    @property
    def salary_display(self):
        if self.salary_min is None:
            return 'Salary not listed'
        return f'${self.salary_min:,} – ${self.salary_max:,} USD / year'

    @property
    def sponsorship_display(self):
        if self.visa_sponsorship is None:
            return 'Sponsorship not specified'
        return 'Sponsorship available' if self.visa_sponsorship else 'Sponsorship not available'

    def __str__(self):
        return f'{self.title} — {self.company}'
