# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

Older history lives in [docs/changelog-legacy/](docs/changelog-legacy/).

## [0.2.0] - 2026-12-28

MKDF is now centred on generating **Docker Compose stacks that run out of the box**.
The Python version is the single active line; the C version is frozen at tag `v1.0.0-c`.

### Added
- Python rewrite: Typer + Rich CLI, FastAPI web UI, Poetry packaging.
- Template factories for web projects and Docker Compose stacks (backends x databases x frontends x infrastructure: Traefik, Prometheus, Grafana, Loki, Promtail, nginx, Redis, RabbitMQ).
- Frontend-to-backend wiring: a browser-reachable API URL is baked into each frontend (Traefik host or published backend port), backends expose `GET /api/health` and read `CORS_ORIGINS`.
- CORS support for Express, Go Fiber and Django.
- Healthchecks for stateful services and `depends_on` with `condition: service_healthy`.
- Host-port allocation that avoids ports in use and ports reserved by Docker containers.
- Regression suite (284 tests, including `docker compose config` over 66 combinations) and a GitHub Actions workflow.
- `rebuild_mkdf.sh` installs MKDF into its own virtualenv (PEP 668 safe).

### Changed
- Compose files are emitted with PyYAML instead of string concatenation.
- Compose project names are slugified.
- Traefik upgraded to v3.6 (v3.0 is incompatible with recent Docker engines); Laravel 12 / PHP 8.3; Go 1.25 for Go Fiber.
- Legacy changelogs moved to `docs/changelog-legacy/`.

### Fixed
- Wrong internal ports and invalid YAML in generated compose files.
- Django and Flask with MongoDB.
- Frontends failing with `vite: not found` (bind mount hiding `node_modules`), and Laravel/Symfony `vendor` being hidden.
- Symfony, Go Fiber, Angular, Svelte and Nuxt templates that did not start.
- Grafana datasources YAML, Traefik port keys (`None:80`), port clashes for Loki/RabbitMQ/nginx.
- nginx `depends_on` and config volume pointing at non-existent paths.

### Removed
- Stray test directories and test binary.

## [0.1.2]
See [docs/changelog-legacy/CHANGELOG_0.1.1.txt](docs/changelog-legacy/CHANGELOG_0.1.1.txt) and the git history.

## [1.0.0-c] - C version (legacy)
Frozen at tag `v1.0.0-c`. See [docs/changelog-legacy/changes-c-v1.0.0.txt](docs/changelog-legacy/changes-c-v1.0.0.txt).

[0.2.0]: https://github.com/Noziop/mkdf/compare/v1.0.0-c...v0.2.0
