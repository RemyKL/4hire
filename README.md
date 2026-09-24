# 4hire

A Django project with a public job search page at `/jobs/`.

## Local setup

The existing project uses Django 5.0. Use Python 3.10–3.12 for that Django
release. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'Django==5.0'
cd hire
python manage.py migrate
python manage.py seed_jobs
python manage.py runserver
```

Open http://127.0.0.1:8000/jobs/ or follow **Search jobs** on the home page.
The seed command creates 12 fictional listings. Running it again keeps existing
listings unchanged and does not create duplicates. It does not fetch real jobs.

To manage jobs and skills in Django's admin:

```sh
python manage.py createsuperuser
```

Then visit `/admin/`. Job search itself requires no login.

## Search behavior

- All supplied filters combine with AND; jobs must include every selected skill.
- Find skills by typing in the skill picker, select a match to add a chip, and
  use its × button to remove it. Suggestions load on demand (up to 10 matches)
  rather than loading the full catalog. Selected skills persist through search
  and pagination. The picker requires JavaScript; keyboard users can use Tab,
  arrow keys, Enter, and Escape.
- Title and city/region/country use case-insensitive partial text matching.
- Salaries are annual USD; advertised and requested ranges must overlap,
  including their boundaries. Missing salaries match only unfiltered searches.
- Work arrangements are Remote, On-site, and Hybrid. Location applies to all.
- Sponsorship supports Yes, No, and unknown. Unknown matches only Any.
- Only active jobs appear, newest first, ten per page. Filters persist through
  pagination and in shareable URLs. Clear filters resets the search.
- Salary amounts must be nonnegative whole numbers. Listings need both salary
  bounds or neither; maximum must be at least minimum.

## Structure

`hire/jobs/models.py` defines Job and Skill. `forms.py` validates search input;
`views.py` filters and paginates the database query. `templates/jobs/job_list.html`
and `static/jobs/jobs.css` provide the plain black-and-white interface.
`admin.py` registers editing screens. `management/commands/seed_jobs.py` supplies
demo data, and `migrations/` creates the required tables.

## Recruiter job management (US11)

Pull the latest code and run `python manage.py migrate` from `hire/`.
Sign up with account type **Recruiter**, or have an administrator set an existing
account's UserRole to Recruiter. This uses the account role supplied by the
accounts app; no additional group or staff privileges are required.

- **My jobs** (`/jobs/mine/`) lists your active and inactive listings.
- **Post a job** (`/jobs/new/`) creates a listing. Your recruiter profile's company
  is prefilled if available. Description is required; skills use the same picker
  as search. Salary needs both bounds or neither, in annual USD.
- **Edit job** updates a listing you own. Uncheck **Active listing** to hide it
  from public search; check it again to republish it.
- Ownership is set from the signed-in user and cannot be changed through the
  posting form. Another recruiter's or an ownerless job cannot be edited here.
- Existing demo listings remain ownerless. Administrators can assign an owner
  using the Job admin; recruiters cannot claim them through the public form.

`JobForm` validates and saves explicitly allowed fields; the recruiter views
enforce role and ownership. `permissions.py` checks the existing recruiter role.
`base.html` and `skill_picker.html` share presentation with public job search.
Application submission remains a separate story.

## Shared skills

Profiles, job listings, and search use the same skill catalog and searchable
chips. Select a suggestion to add it, or use its × button to remove it.

- Recruiters can create a missing skill with **Add “…”** in the job create/edit
  form. This saves the catalog entry immediately, even before saving the job.
- Administrators manage skills in Django admin. Job seekers and public search
  can select existing skills but cannot create catalog entries.
- Skill names normalize whitespace and Unicode, and prevent case-insensitive
  duplicates. Exact matches appear first in suggestions.
- Run migrations before using the updated profile form. Recognized skills from
  old profile text are mapped to catalog entries. The obsolete free-text field
  is removed; profiles now use only selected catalog skills.

`JobSeekerProfile.skills` is a many-to-many relationship to `jobs.Skill`.
`skill_create` validates permissions and names; `skill_search` supplies
suggestions. The shared picker template and JavaScript serve all three screens.

## Verification

From `hire/`:

```sh
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

Tests use a separate temporary database. The repository tracks its SQLite
database; keep local demo-data changes out of source commits. Migrations and
the seed command are the reproducible source of the new schema and demo data.
