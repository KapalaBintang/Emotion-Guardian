## Summary
Briefly describe what this PR changes and why.

Related issue(s): Closes #

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Refactor / cleanup
- [ ] Tests / evaluations
- [ ] Documentation
- [ ] CI / infrastructure

## Checklist
- [ ] I followed the project's architecture rules (AI orchestrates, deterministic rules govern actions; no business logic in routes).
- [ ] Existing API contracts (`/api/v1/interact`, `/api/v1/dashboard/*`) remain backward-compatible.
- [ ] No secrets, `.env*` files, WiFi credentials, or personal audio files are committed.
- [ ] Unit/integration tests pass (`uv run pytest` in `backend/`).
- [ ] Linting passes (`uv run ruff check .` / `npm run lint` as applicable).
- [ ] Documentation updated where behavior or configuration changed.

## How to Test
Provide concrete commands or steps reviewers can run to verify this PR.
