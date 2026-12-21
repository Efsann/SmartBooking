# SmartBooking contributor instructions

- Work only in this project. Keep changes reviewable and update PROJECT_STATUS.md with actual verification results.
- Record the commands, database version and skipped environment checks in TEST_RESULTS.md. Use an isolated test database and verify a restore before an incompatible migration.
- Use PostgreSQL for integration tests. The booking invariant depends on its GiST exclusion constraint.
- Keep timestamps timezone-aware and render business time in Asia/Baku. Store money as integer qəpik.
- Preserve tenant boundaries and historical prices. Never include customer details in public tracking or logs.
- Use Alembic for schema changes. Keep production credentials, tunnel tokens, backups and signing material outside version control.
- Run backend tests, frontend tests and build, and browser acceptance tests before reporting a release ready. Report any skipped infrastructure checks.
- External deployment, publication and remote pushes require explicit authorization.
