from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Skill(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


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
