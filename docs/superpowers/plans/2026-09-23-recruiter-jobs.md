# Recruiter jobs implementation plan

Approved for inline implementation. Spec: ../specs/2026-09-23-recruiter-jobs.md.

- [x] Write integration tests for login/role/ownership restrictions, creation,
  editing, active visibility, validation, skills, CSRF, and My jobs pagination.
- [x] Extend Job with owner and updated time; generate nullable-safe migration.
- [x] Add explicit-field JobForm, recruiter guard and create/edit/list views.
- [x] Share jobs base/skill-picker templates, add form/list pages and navigation.
- [x] Update admin and README, run migrations and complete test/check suite.
- [x] Review changed code and verify browser posting/editing and mobile layout.

Ruling: reuse the UserRole recruiter role newly present on upstream main instead
of a new group. Work is on us11-post-and-edit-job-roles from upstream main.
Local demo DB was stashed before switching and will be restored and migrated;
the tracked upstream DB is preserved separately before local restoration.

Verification: 36 tests passed, Django checks passed, no missing migrations.
Independent review found no actionable issues. Browser QA used a separate
temporary database: recruiter login, company prefill, salary-error recovery with
skills preserved, posting, editing title/skills, deactivation, and absence from
public search all passed. At 390px the page fits without horizontal overflow.

## Completed follow-up and validation

- Share the catalog and chip picker with seeker profiles; save many-to-many
  selections and retain existing privacy restrictions.
- Add permission-checked inline skill creation and normalized unique names.
- Migrate profile skill text, consolidate duplicate job-skill links, and remove
  the temporary text archive through a subsequent migration.
- Share the jobs stylesheet and layout with home, authentication, people, and
  profile pages.
- Validation: 53 Django tests pass, system checks pass, no pending model
  migrations, and git diff whitespace checks pass. Browser checks cover job
  posting/editing, skill creation, profile selection/removal persistence, and
  the shared signup presentation.
- Deployment: run `python manage.py migrate` from `hire/` before serving the
  updated app. Migration 0005 intentionally discards archived profile text.
- Keep the tracked local SQLite database out of the feature commit.
