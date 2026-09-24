from django.contrib.auth import get_user_model
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import JobSeekerProfileForm, RecruiterProfileForm, SignUpForm, ProjectFormSet, CandidateSearchForm
from django.core.paginator import Paginator
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from jobs.permissions import recruiter_required
from .selectors import candidate_queryset, radius_candidates
from .models import JobSeekerProfile, RecruiterProfile, UserRole

User = get_user_model()


def is_recruiter(user):
    account_role = UserRole.objects.filter(user=user).first()
    return account_role is not None and account_role.role == UserRole.Role.RECRUITER


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data["role"]
            UserRole.objects.create(user=user, role=role)
            auth_login(request, user)
            return redirect("accounts.profile")
    elif request.method == "GET":
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


def login(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            UserRole.objects.get_or_create(user=user)
            auth_login(request, user)
            return redirect("home.index")
    elif request.method == "GET":
        form = AuthenticationForm(request)

    return render(request, "accounts/login.html", {"form": form})


@login_required
@require_POST
def logout(request):
    auth_logout(request)
    return redirect("home.index")


@login_required
def profile(request):
    recruiter_view = is_recruiter(request.user)
    if recruiter_view:
        profile_model = RecruiterProfile
        form_class = RecruiterProfileForm
        template_name = "accounts/recruiter_profile_form.html"
    else:
        profile_model = JobSeekerProfile
        form_class = JobSeekerProfileForm
        template_name = "accounts/profile_form.html"

    existing_profile = profile_model.objects.filter(user=request.user).first()

    project_formset = None
    if not recruiter_view:
        project_formset = ProjectFormSet(
            request.POST if request.method == 'POST' and 'projects-TOTAL_FORMS' in request.POST else None,
            instance=existing_profile or JobSeekerProfile(user=request.user), prefix='projects',
        )
    if request.method == "POST":
        form = form_class(request.POST, instance=existing_profile)
        form_valid = form.is_valid()
        projects_valid = (project_formset is None or not project_formset.is_bound or project_formset.is_valid())
        if form_valid and projects_valid:
            with transaction.atomic():
                saved_profile = form.save(commit=False)
                saved_profile.user = request.user
                if existing_profile:
                    saved_profile.save(update_fields=[name for name in form.Meta.fields if name != 'skills'])
                else:
                    saved_profile.save()
                form.save_m2m()
                if project_formset is not None and project_formset.is_bound:
                    project_formset.instance = saved_profile
                    project_formset.save()
            if not recruiter_view and not saved_profile.location_choice_made:
                return redirect('accounts.profile_location')
            return redirect("accounts.profile")
    else:
        form = form_class(instance=existing_profile)

    selected_skills = []
    if not recruiter_view:
        selected_skills = (form.cleaned_data.get('skills', []) if form.is_bound
                           else existing_profile.skills.all() if existing_profile else [])
    return render(request, template_name, {
        "form": form, "selected_skills": selected_skills,
        "project_formset": project_formset, "profile": existing_profile,
    })


@login_required
def people(request):
    recruiter_view = is_recruiter(request.user)
    people = User.objects.select_related(
        "account_role",
        "jobseekerprofile",
        "recruiter_profile",
    ).exclude(pk=request.user.pk)

    if recruiter_view:
        people = people.filter(
            Q(account_role__role=UserRole.Role.RECRUITER)
            | Q(jobseekerprofile__visible_to_recruiters=True)
        )

    people = people.order_by("username", "pk")

    return render(
        request,
        "accounts/people.html",
        {"people": people, "is_recruiter": recruiter_view},
    )


@login_required
def public_profile(request, user_id):
    person = get_object_or_404(
        User.objects.select_related(
            "account_role",
            "jobseekerprofile",
            "recruiter_profile",
        ),
        pk=user_id,
    )
    account_role = getattr(person, "account_role", None)
    role = account_role.role if account_role else UserRole.Role.JOB_SEEKER

    if role == UserRole.Role.RECRUITER:
        profile = getattr(person, "recruiter_profile", None)
        return render(
            request,
            "accounts/public_profile.html",
            {
                "person": person,
                "profile": profile,
                "is_recruiter_profile": True,
            },
        )

    profiles = JobSeekerProfile.objects.select_related("user").filter(user=person)
    if is_recruiter(request.user):
        profiles = profiles.filter(visible_to_recruiters=True)

    profile = get_object_or_404(profiles)
    return render(
        request,
        "accounts/public_profile.html",
        {
            "person": person,
            "profile": profile,
            "is_recruiter_profile": False,
        },
    )


@recruiter_required
@never_cache
@require_GET
def candidates(request):
    recruiter_profile = RecruiterProfile.objects.filter(user=request.user).first()
    work_origin = recruiter_profile.work_location if recruiter_profile else None
    override = request.session.get('candidate_search_origin')
    origin = override or work_origin
    params = request.GET.copy()
    if not params.get('center') and origin:
        params['center'] = origin['id']
    form = CandidateSearchForm(params)
    page_obj = city_page = None
    if form.is_valid():
        filters = form.cleaned_data
        if filters.get('radius') and (not origin or filters['center'] != origin['id']):
            form.add_error('radius', 'Your search center expired or changed. Choose it again.')
        else:
            matches = candidate_queryset(filters)
            if filters.get('radius'):
                matches, possible = radius_candidates(matches, origin, filters['radius'])
                city_page = Paginator(possible, 10).get_page(request.GET.get('city_page'))
            page_obj = Paginator(matches, 10).get_page(request.GET.get('page'))
    params.pop('page', None)
    params.pop('city_page', None)
    return render(request, 'accounts/candidates.html', {
        'form': form, 'page_obj': page_obj, 'city_page': city_page,
        'origin': origin, 'using_work': bool(work_origin and not override),
        'has_work_location': bool(work_origin), 'has_override': bool(override),
        'filter_query': params.urlencode(),
        'selected_skills': form.cleaned_data.get('skills', []),
    })
