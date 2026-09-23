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

## Verification

From `hire/`:

```sh
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

Tests use a separate temporary database. The original repository tracks its
SQLite database and some Python bytecode; migrations and the seed command are
the reproducible source of the new schema and demo data.
