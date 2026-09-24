# 4hire

A Django project with a public job search page at `/jobs/`.

## Local setup

The existing project uses Django 5.0. Use Python 3.10–3.12 for that Django
release. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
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

## Candidate search (US12)

Recruiters use **Find candidates** (`/candidates/`). All selected skills must
match; location text matches public city/region/country, and project text matches
project titles or descriptions. Filters combine with AND. Only active job seeker
profiles visible to recruiters are included. Results are paginated and link to
existing profiles. Candidates can add, edit, or remove up to 20 projects from
Profile; project edits save atomically with profile edits.

After their first profile save, job seekers go directly to **Location preferences**.
They explicitly choose an address, city-only location, or no location. Confirming
one of these choices completes this step; later profile edits do not repeat it.
Profiles with no recorded choice show a reminder. Existing verified city/address
preferences are marked complete by migration 0008.

**Manage location preferences** on a saved seeker profile offers three choices:

- **Address:** a private confirmed address is used for radius matching. Recruiter
  pages show only the city/region/country, never the address or coordinates.
- **City only:** the city point and optional bounding rectangle are saved. Any
  previously saved private address and precise point are replaced.
- **Do not use my location:** removes the saved location. The profile remains
  discoverable when no location filter is supplied.

Selecting **Find location** sends a POST to Django, which calls Geoapify. A
notice beside the button explains this; there is no separate consent checkbox.
Choose a returned match and confirm it before anything is saved. Address lookup
requires overall confidence 1, a house number and street, and either a building
full_match or a complete amenity address (full_match/inner_part) with explicit
city, street, and building confidence all equal to 1. Lower-confidence places
and street/city fallbacks remain rejected.
Partial matches are rejected with a correction message, never silently accepted.
This conservative rule can reject legitimate addresses with weaker data.
Confirmation is not proof of residence or a guarantee of rooftop accuracy.

Recruiters can save a verified private **Work location** from their profile. It
is the default search center across sessions; it is not shown on public profiles.
The collapsed **Distance (optional)** section lets them choose another center
for the current session or return to their work location, then supply a radius
of 1–500 miles. Address-based matches use straight-line geocoded distance, not
travel time. City-only possibilities appear in a separate section when the city
bounding rectangle overlaps the circle; without bounds, only the city center is
checked. These are explicitly unconfirmed, approximate possibilities, not exact
radius matches. No-location candidates are excluded from radius results. Each
section has its own pagination. Centers are session-bound, so radius-search URLs
cannot transfer a private center to another user/session.

### Geoapify setup

1. Create a free account/project at https://myprojects.geoapify.com/ and obtain
   its Geocoding API key. Review the current quota and provider terms.
2. Create `.env` beside this README and `.gitignore`, containing
   `GEOAPIFY_API_KEY=your-key`. It is ignored by Git. Alternatively set the
   server environment variable (which takes precedence):

   ```sh
   export GEOAPIFY_API_KEY="your-key"
   cd hire
   python manage.py migrate
   python manage.py runserver 127.0.0.1:8001
   ```

   Stop the previous development server before restarting on the same port.
   The project loads this one setting from the root `.env` automatically,
   supporting plain or quoted values. Shell expressions are not executed.
   Never commit the key or place it in JavaScript.
3. Sign in as a job seeker, save a profile, open **Manage location preferences**,
   and try a known address. Confirm the displayed match. Then sign in as a
   recruiter, choose a search center and test a radius.

Without a key, location lookups show a configuration message; profile/project
editing and candidate searches without radius continue working. Provider errors
leave the existing location intact. Tests mock external responses and require
no key. A live smoke test verified a public library address, city lookup, and
rejection of a city-only result submitted as an address.

The application uses Python HTTPS with the certifi CA bundle (certificate
verification stays enabled), with an 8-second
lookup timeout and 10 lookups per user per minute. Pending confirmations expire
in 10 minutes. Default Django local-memory caching is suitable for this
single-process development setup; configure a shared cache before running
multiple workers so confirmation storage and rate limits remain consistent.
Do not log provider request URLs (they contain addresses and the API key).
Inputs are transmitted to Geoapify only when the user selects Find location;
provider privacy and attribution links appear in the interface.

Location fields are optional, and existing profiles default to no shared location.
US12 adds no job-location changes, map interface, clustering, saved searches,
recommendations, messaging, or application workflow. Distance calculations run
in Python after candidate filters and before pagination, appropriate for this
small project; larger datasets should use indexed spatial database queries.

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
