# US12: Candidate search

Approved scope: recruiter-only search by all selected catalog skills, public
location text, and project title/description. Add owner-editable projects to
existing profiles. Preserve recruiter visibility restrictions. No job model
changes, maps, clustering, saved searches, recommendations, or applications.

Location is independently managed: none, city only, or private address for
radius matching. Geoapify lookups happen server-side on explicit POST, with
CSRF, authentication, timeout and per-user throttling. Require full-confidence
building/full-match addresses, never silently accept street/city fallbacks.
Show a result for explicit owner confirmation; bind short-lived choices to the
session, purpose and input. No API keys or precise candidate coordinates reach
recruiter HTML. Switching to city/none erases prior precise location.

Recruiter search center is separately resolved and confirmed, session-bound,
then referenced by an opaque identifier in GET searches. Radius is straight-line
miles (1–500), not commute time. Exact-address matches within radius are shown
first; city-only candidates whose geographic bounding rectangle overlaps the
circle appear separately as possible matches. If bounds are absent, use city
center and explain reduced coverage. No-location profiles are excluded only
when location filters are supplied. Both sections have independent pagination.

SQLite distance calculation in Python is acceptable for the classroom dataset;
filter/prefetch first, compute before pagination. No unbounded external API calls
per candidate. Store only selected location fields, precision, point and bounds.
All data is self-reported; a geocoder result is not proof of residence or perfect
coordinate accuracy. Provider failures never fabricate successful coordinates.

Approved refinement: remove separate lookup consent checkbox; explain provider
transmission beside Find location. Preserve explicit match confirmation. Add a
private verified recruiter work location as a persistent default, with session
overrides and an action to restore the default. Distance controls are collapsed
when unused and expanded for active/invalid radius input. Work location does not
change job office data or public recruiter profiles.
