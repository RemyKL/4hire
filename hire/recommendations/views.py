from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from jobs.models import Job
from applications.models import Application


# Create your views here.
@login_required
def recJobs(request):
    profile = getattr(request.user, 'jobseekerprofile', None)
    recommendations = []

    if profile:
        userSkills = set(profile.skills.values_list('pk', flat=True))

        applied_job_ids = []
        if request.user.is_authenticated:
            applied_job_ids = Application.objects.filter(
                applicant=request.user
            ).values_list('job_id', flat=True)

        jobs = Job.objects.prefetch_related('skills').all()

        for job in jobs:
            jobSkills = {s.pk for s in job.skills.all()}
            overlap = userSkills & jobSkills
            if overlap:
                recommendations.append({
                    'job': job,
                    'score': round(len(overlap) / len(jobSkills) * 100),
                    'matched': [s.name for s in job.skills.all() if s.id in overlap],
                })

        recommendations.sort(key=lambda r: r['score'], reverse=True)


    return render(request, "recommendations/recJobs.html", {'recs': recommendations})

@login_required
def recCands(request):
    return render(request, "recommendations/recCands.html")