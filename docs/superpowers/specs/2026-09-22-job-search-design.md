# Job search design

The user approved implementing the in-chat design and file structure: a job
seeker searches jobs by title, skills, location, annual USD salary, work
arrangement, and sponsorship. Appearance stays black and white and simple.

Use the existing Django and SQLite project. Add a jobs app with Job and Skill
models, a validated GET form, one listing view, and server-rendered HTML.
All filters combine with AND; selected skills must all match. Title and
city/region/country use case-insensitive partial matching. Salary uses inclusive
range overlap; unknown salaries are excluded only when filtering salary.
Jobs have either both salary bounds or neither. Negative or reversed salaries
are invalid. Work arrangement is remote/on-site/hybrid. Sponsorship is yes/no/
unknown, with unknown matching only Any. Location also applies to remote jobs.

Only active jobs appear, newest first with primary key as tie-breaker. Ten jobs
per page; navigation preserves all filters. Invalid inputs get inline errors
without misleading results. Clear filters returns to /jobs/. Empty results
receive a useful message. Results include all searchable attributes and company.

Job stores title, company, description, city, region, country, salary bounds,
work arrangement, nullable sponsorship, active flag, and creation time. Skill
stores a unique name and links to jobs through a many-to-many relationship.
Salary integrity is checked by validation and database constraints.

Admin handles data entry for now. An idempotent command loads fictional demo
jobs. Add a home-page link, README setup instructions, migrations, and tests.
No accounts, applications, maps, or recruiter posting workflow in this story.

Verify filter combinations, inclusive salary edges, missing data, validation,
pagination, inactive exclusions, idempotent seeding, migrations, and responsive
desktop/mobile rendering. Use white backgrounds, black text and borders,
visible labels and focus, and standard HTML controls without JavaScript.

## Approved follow-up: searchable skill picker

The user subsequently requested replacing the checkbox list with searchable,
removable skill chips. This supersedes the no-JavaScript constraint for the
skill picker only. A small vanilla JavaScript file fetches up to ten matching
skills from `/jobs/skills/` after typing, excludes already selected skills, and
adds/removes chips with hidden `skills` inputs. The existing validated GET job
search and AND matching stay unchanged. Selected chips survive search,
pagination, and unrelated validation errors. Mouse and keyboard operation,
request cancellation, empty results, and request failures are handled.
