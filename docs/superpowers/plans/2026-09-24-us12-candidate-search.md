# US12 implementation plan

1. Test role/privacy/filter behavior, exact geocoding rejection, owner-bound
   confirmation, preference clearing, project ownership, and distance grouping.
2. Add optional candidate location metadata and Project; migrate without
   changing existing candidate visibility or job fields.
3. Add Geoapify adapter, throttled lookup/confirmation and location preferences.
4. Add project formset and recruiter search query, forms, templates and nav.
5. Run suite/checks/migration checks; browser-check owner and recruiter flows.
6. Document API-key setup, provider attribution, precision limits and scope.

Work stays on us12-candidate-search; no push/merge requested this turn.

Completed: models/migration, projects, verified location preference flow,
recruiter filters, radius grouping and independent pagination, setup documentation.
Review found an invalid replacement lookup could leave an old choice confirmable;
a failing regression reproduced it and the fix invalidates choices before form
validation. Location saves update only location fields; profile saves update only
profile form fields, preventing stale snapshots from overwriting each other.

Validation: 76 tests pass; Django checks and migration drift checks pass. Browser
QA used a separate temporary database: add multiple projects, save/reload, search
as recruiter, missing-key error, and (with a test-only transport fixture) explicit
search-center confirmation and separate exact-address/city possibility groups.
No real-provider lookup was performed because the user has no API key yet.

API setup follow-up: root .env loading added with environment precedence and
owner-only file permissions; key is ignored by Git. HTTPS uses certifi without
disabling certificate validation. Live Geoapify smoke tests accepted a public
library address and Atlanta city lookup, and rejected Atlanta as an address.
78 tests pass after configuration changes. No candidate addresses were used
in live tests.

Approved UI/default-location follow-up: removed lookup checkbox, retained provider
notice and match confirmation. RecruiterProfile stores a private verified work
location, used by default across sessions, with session overrides and reset.
Distance controls are compact/collapsible. Migration 0007 applied locally.
81 tests pass; browser verified collapse/expansion and restoring work default.

Address/onboarding correction: Geoapify returned 1105 W Peachtree St NW as an
amenity/inner_part despite all confidence scores being 1. Accept this combination
only with explicit city/street/building confidence 1 and complete address fields.
Regression tests retain rejection of partial/missing-confidence places. Live
lookup and confirmation of the supplied address passed in an isolated database.
First profile save now prompts a location choice; confirmation or declining
completes it, failed lookup does not. 84 tests pass.

Final pre-approval QA: 91 tests pass, including exact radius boundary, private
city exclusions, literal project search and escaping, project cap/unsafe URL
rollback, confirmation recovery, and preserving filters while changing centers.
Independent review found two P2 issues (filter loss and broken confirmation
retry); both reproduced and fixed with regression tests. Browser live lookup
confirmed Python + dashboard + 10 miles survive center replacement.

UI polish: numbered find/confirm steps, bordered address choices, secondary
remove buttons, improved form spacing, project numbering, contextual empty
results, expandable city precision explanation, and pagination only when needed.
All changes remain uncommitted pending the user's review and approval.
