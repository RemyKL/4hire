from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from jobs.models import Job
from applications.models import Application
from django.contrib.auth import get_user_model
from accounts.models import JobSeekerProfile
from django.http import JsonResponse
from django.views.decorators.http import require_POST


User = get_user_model()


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

        hidden_ids = set(request.session.get('cart', [])) | set(request.session.get('skipped', []))

        jobs = (
            Job.objects.prefetch_related('skills')
            .exclude(id__in=applied_job_ids)
            .exclude(id__in=hidden_ids)
        )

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
    user = request.user
    jobs = Job.objects.filter(posted_by=user)

    recommendations = []

    profiles = list(
        JobSeekerProfile.objects
        .filter(visible_to_recruiters=True)
        .select_related('user')
        .prefetch_related('skills')
    )
    
    for job in jobs:
        jobSkills = {s.pk for s in job.skills.all()}
        already_applied = set(Application.objects.filter(job=job).values_list('applicant_id', flat=True))
        recommendedCandidates = []


        for candidate in profiles:
            if candidate.user_id in already_applied:
                continue;
            overlap = jobSkills & {s.id for s in candidate.skills.all()}
            if overlap:
                recommendedCandidates.append({
                    'profile': candidate,
                    'score': round(len(overlap) / len(jobSkills) * 100),
                    'matched': [s.name for s in candidate.skills.all() if s.id in overlap],
                })
        recommendedCandidates.sort(key=lambda r: r['score'], reverse=True)

        recommendations.append({
            'job': job,
            'candidates': recommendedCandidates
        })
    

    return render(request, "recommendations/recCands.html", {'recs': recommendations})

@login_required
@require_POST
def skip(request, id):
    skipped = request.session.get('skipped', [])
    if id not in skipped:
        skipped.append(id)
        request.session['skipped'] = skipped
    return JsonResponse({'status': 'ok'})