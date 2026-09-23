# Job Search Implementation Plan

> Execution: implement inline using executing-plans and test-driven-development.
> The user explicitly approved starting all implementation in this session.

**Goal:** Deliver the approved searchable job list at /jobs/.
**Architecture:** Django models, validated GET form, filtered QuerySet, template.
**Tech Stack:** Existing Django 5.0 environment, SQLite, HTML, CSS.
**Spec:** ../specs/2026-09-22-job-search-design.md

## Global constraints

- Annual USD salary ranges, inclusive overlap; unknown excluded when filtering.
- AND across filters and across selected skills; no extra frontend dependency.
- Public active listings, 10 per page, stable newest-first order.
- Black-and-white responsive interface; no unrelated platform stories.

## Review focus

- Zero salary must be treated as supplied rather than false.
- Unknown salary/sponsorship must not masquerade as known values.
- Multiple skill parameters and special characters survive pagination.
- Invalid input must not fall back to unfiltered results.
- Rerunning demo seeding must not duplicate or modify unrelated jobs.

## Task 1: Data, validation, and search

Files: jobs/{models,forms,views,urls,apps,tests}.py, jobs/migrations/;
hire/{settings,urls}.py. Interfaces: Job, Skill, JobSearchForm, job_list.

- [ ] Add a public route test, run it and observe missing-route failure.
- [ ] Add model and search integration tests using actual database fixtures.
- [ ] Define Job/Skill, salary constraints, form fields and clean validation.
- [ ] Build the GET view with sequential skill filters, salary overlap, and
      pagination; register app/route and generate migration.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 python3 manage.py test` in hire/.

## Task 2: Interface and demonstration data

Files: jobs/templates/jobs/job_list.html, jobs/static/jobs/jobs.css,
jobs/admin.py, jobs/management/commands/seed_jobs.py; home template; README.md.
Consumes Job/Skill/form/page context. Produces usable search UI and seed command.

- [ ] Add tests for result display, escaped content, invalid input feedback,
      pagination links with repeated skills, and idempotent demo seeding.
- [ ] Run the tests before corresponding implementation.
- [ ] Add labeled native controls and result articles, CSS, admin registration,
      and fictional seed jobs; document exact setup and verification commands.
- [ ] Run full tests, check, and makemigrations --check --dry-run.
- [ ] Inspect desktop/mobile UI, error/empty states, and repeated-skill paging.

## Progress and rulings

- Baseline: zero existing tests; Django system checks pass.
- Design approval in conversation authorizes execution without further gates.
- An isolated temporary worktree is used because the app-managed worktree path
  was outside the writable sandbox. Final files will be delivered to the user's
  original workspace after verification, without committing or merging.
- Task 1 complete: public route first failed with 404, then passed. Search and
  validation tests were written before implementation. Full suite passes.
- Task 2 complete: result UI, seed command, pagination and validation tested;
  desktop (1200px) and mobile (390px) inspected in browser, including combined
  filters, reversed salary error, and no horizontal mobile overflow.
- Review found SQLite LIKE only folds ASCII. A regression test reproduced
  failures for accented title/city/region. Use escaped iregex, which Django's
  SQLite backend evaluates with Unicode-aware Python regular expressions.
  Literal punctuation is tested so user input cannot act as a regex pattern.
- Final isolated verification: 21 tests passed; Django check passed; no missing
  migrations; migration and seed command both ran successfully.
