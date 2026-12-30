# Contributing to MKDF

Thanks for helping! MKDF is in beta: bug reports with a reproducible command are the most useful contribution.

## Report a bug
Open an [issue](https://github.com/Noziop/mkdf/issues/new/choose) with the output of `mkdf --version`, your OS, Python and Docker versions, the exact command and what you expected. **Never paste real secrets.**

## Develop
```bash
git clone https://github.com/Noziop/mkdf && cd mkdf
pip install poetry
poetry install --with dev
poetry run pytest          # the suite includes a `docker compose config` matrix (needs Docker)
poetry run ruff check src --select F821,F811,E9
```

## Pull requests
- Branch from `main`; one topic per PR; add or update tests.
- [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:`...); `!` marks a breaking change.
- Add a line under `[Unreleased]` in `CHANGELOG.md`.
- Update `docs/en` and `docs/fr` together.
- CI must be green. Releases are made by the maintainer.

By contributing you agree that your work is released under the AGPL-3.0.
