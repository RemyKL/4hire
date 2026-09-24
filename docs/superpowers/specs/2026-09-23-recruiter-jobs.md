# Recruiter job posting and editing

User-approved story: recruiters post and edit their own job roles. Keep the
existing minimal black-and-white appearance and searchable skill picker.

After fetching latest main (eefbdb9), the accounts app already supplies UserRole
and RecruiterProfile. Use UserRole.RECRUITER rather than introducing the previously
proposed group. This avoids a competing authorization mechanism.

Add nullable posted_by (User foreign key, SET_NULL) and auto-updated updated_at
to Job. Existing listings stay valid and admin-managed without an owner.
Add JobForm (ModelForm), requiring description and reusing model salary rules.
Only explicitly listed content fields may be submitted; ownership is assigned
server-side. Skills use existing records and the shared chip picker.

Public search remains public. /jobs/mine/, /jobs/new/, /jobs/<id>/edit/ require
login and the recruiter role. Ownership is checked for both GET and POST editing.
My jobs includes only owned listings, active and inactive, with pagination.
Successful saves redirect to My jobs with a message; invalid submissions preserve
input and show errors. Setting inactive removes a listing from public search.
New listings default active. Existing recruiter profile company may prefill the
new form but remains editable. No applications, deletion UI, or new signup flow.

Reuse a shared jobs base template, existing CSS, and a skill-picker partial.
Add navigation to discover recruiter management from account and job pages.
Verify role/ownership restrictions, forged owner data, required fields and salary
rules, skills on create/edit, errors, publication visibility, and browser flows.

## Approved follow-up scope

Profiles and jobs share one Skill catalog and the same searchable chip picker.
Recruiters create missing skills inline while posting/editing jobs; authorized
admin users manage skills through Django admin. Seekers only select existing
skills. Creation is immediate and independent of saving the job. Names normalize
Unicode and whitespace, with a unique case-folded key preventing duplicates.
Exact matches rank first in the limited suggestion list.

Profile skills move from text to a many-to-many relationship. The migration maps
recognized names and merges duplicate catalog entries while retaining job links.
At the user's request, migration 0005 removes the temporary legacy-text archive
because this is an early development project without real users.

All public-facing pages reuse the minimal monochrome layout, navigation, form
controls, and spacing. Django admin retains its built-in interface.
