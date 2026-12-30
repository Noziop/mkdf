# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

Older history lives in [docs/changelog-legacy/](docs/changelog-legacy/).

## [Unreleased]

## [0.8.1] - 2026-12-30

### Added
- Community files: `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue forms (bug report, feature request) and a pull request template.
- CI: informational `portability` job: full test suite on macOS (green) and a smoke test on Windows (the full suite still has about 37 Linux-specific failures there). It does not block merges.

### Fixed
- macOS: `is_path_safe` did not recognise `/etc` (a symlink to `/private/etc`) as a system folder; the typed path is now checked as well as the resolved one.
- The CLI no longer crashes with `UnicodeEncodeError` when its output encoding cannot represent the emoji and box characters (Windows cp1252 console or redirected output): they are replaced by `?`. Found by the new Windows smoke test.

## [0.8.0] - 2026-12-30

### Security
- Generated stacks: every `*_PASSWORD` and `SECRET_KEY` in `.env` is now random and different per service and per project (no more `password` / `your-super-secret-key-here`); Grafana reads its admin password from `.env`.
- Generated stacks: databases, Redis, RabbitMQ, Prometheus, Grafana, Loki and the Traefik dashboard are published on `127.0.0.1` only instead of every network interface.
- Dependencies: `fastapi >=0.162`, `starlette >=1.3` and `anyio >=4.14` (the previous floors had known vulnerabilities); `pip-audit` reports none for the runtime dependencies.

### Fixed
- Settings menu, *Set Preferred templates* and *Set Preferred Docker combo*: crashed with `NameError: TEMPLATE_CATEGORIES` since 0.5.3 (an import was lost in a cleanup). Tests now cover the whole settings menu, and a test fails on any undefined name.
- Duplicated header and class in the FastAPI service template and redundant imports in the success panel removed.
- PyPI metadata: *Bug Tracker* and *Changelog* links pointed to a repository that does not exist; the classifier no longer claims `OS Independent` (Linux with Docker is the tested platform); Python 3.13 declared.
- `LICENSE` is now the official AGPL-3.0 text so GitHub detects it.

## [0.7.0] - 2026-12-30

### Added
- Web interface, Pattern Creator: *Initialise a local git repository* and *Create a GitHub repository* (with Public and Organisation). The pattern must be inside one new top-level folder (`my-app/{src/,docs/}`); the repository is created in that folder only. Several top-level folders, only files, `..` or an existing folder are refused before anything is created, so nothing already in the chosen folder can be committed or pushed. `/create_pattern` accepts `git`, `github`, `public`, `org`.

## [0.6.0] - 2026-12-30

### Added
- Web interface: *Initialise a local git repository* (Templates and Docker tabs), the counterpart of `--git`. `/create_template` and `/create_docker` accept `"git": true`; `/api/options` reports `git.available`.

### Fixed
- Web interface: the GitHub (or git) outcome was shown twice after a creation (in the main message and under it); it is now shown once.

## [0.5.3] - 2026-12-29

### Fixed
- The "Location" and `cd` line of the success panel after a pattern was wrong when the pattern started with braces or `..` (`cd .../{x,y}`); it now shows the deepest folder containing everything created.
- `--verbose` did nothing; it now shows the internal details (free ports, subnet).
- A configuration file that is not valid JSON is moved to `config.json.bad` with a message, instead of being silently ignored and then overwritten by the next setting. A JSON value that is not an object is handled the same way.
- The settings menu no longer writes every default into `config.json`: only values that differ from the defaults are saved, so a default changed in a later version still applies.
- The main menu says so when the choice is invalid instead of redrawing silently.

### Changed
- Settings menu option 7 is now "Set log level" (config key `console_log_level`, default `WARNING`); the old `enable_logging` / `log_level` keys were never read.

### Removed
- `help` and `interactive` from the internal list of known commands (neither exists), and a second copy of several functions in the interactive menu code.

## [0.5.2] - 2026-12-29

### Fixed
- `mkdf web stop` / `status` / `start` no longer trust a stale PID file: the recorded process must really be the MKDF server. After a crash or reboot the number may belong to another program, which `stop` used to terminate (and which made `start` answer "already running").
- `is_path_safe` compared text prefixes (so `/library`, `/binary`, `/etcetera` were refused) and ignored symlinks. It now compares whole path components after resolving symlinks and `..`, adds `/lib64`, `/lib32` and `/System`, and refuses `/` itself.
- Well-known files without extension (`Makefile`, `Dockerfile`, `LICENSE`, `README`, `Procfile`, `CODEOWNERS`...) are created as files, not folders; `mkdf Makefile` no longer answers "No such command".
- `mkdf create x docker` (no component) no longer writes an empty `services: {}` compose file: it is an error.
- Port options (`--backend-port` … `--traefik-dashboard-port`, `mkdf web --port`) only accept 1024–65535, and `--subnet` must be an IPv4 network with a prefix (`172.20.0.0/16`). `--backend-port 99999` or `--subnet garbage` used to produce an invalid `docker-compose.yml`; `mkdf web --port 99999` crashed with a traceback.
- Unbalanced braces (`mkdf 'a/{b,c'`) are an error instead of creating only part of the structure and reporting success.

## [0.5.1] - 2026-12-29

### Fixed
- **`--force` could empty the folder you are in.** `mkdf create . app --force` (or `""`, `..`, `./`) deleted the current folder's content. Replacing the current folder, its parents, your home folder or `/` is now refused (symlinks resolved), in expert mode, guided mode and plain-path mode, and by the library (`create_directory`).
- A failed creation now exits with code 1: unknown template (`mkdf create x nosuch`), unknown component, unexpected error. Guided mode no longer prints the success panel after a failure.

## [0.5.0] - 2026-12-29

### Added
- `--git`: initialise a local git repository (`.gitignore`, `.env.example`, initial commit) without GitHub or `gh`, as an undo point while coding. Guided mode and the interactive menu offer it when no GitHub repository is created or `gh` is missing. `--github` still includes it.

## [0.4.4] - 2026-12-29

### Fixed
- Guided mode and interactive menu: a relative project path (`.`, `demo`, `../x`) was resolved under `~/projects/` (so `.` created the project in `~/projects/`). It is now relative to the current folder; an empty answer still means `~/projects/`.

## [0.4.3] - 2026-12-29

### Changed
- The CLI no longer prints `INFO - Found free port: …` lines when creating a Docker stack. Only warnings and errors are shown; set `MKDF_LOG_LEVEL=INFO` (or `DEBUG`) to see the details.

### Documentation
- Demo GIFs in the README (CLI, guided mode, web interface), generated in Docker from versioned scripts (`docs/assets/tapes/`).

## [0.4.2] - 2026-12-29

### Documentation
- Full audit of the docs (EN + FR): status now v0.4.x, Laravel and real-browser verification, `mkdf web` in the quick start, no-overwrite / `--force` note, Node 22, React hot reload, pip cache tip for upgrades, history in `web.db`, standalone Laravel template, squash-merge workflow, complete test table, compare links for 0.2.6 to 0.4.1.

## [0.4.1] - 2026-12-29

### Fixed
- **The CLI no longer destroys what exists.** `mkdf keep/` deleted an existing `keep` folder with everything in it, and `mkdf note.txt` emptied an existing file (the library defaults were `overwrite=True`). Existing items are now reported (`[SKIP] ... already exists`) and left untouched, in plain-path mode, pattern mode and the interactive menu; `--force`/`-f` replaces them explicitly. A pattern can be run twice safely.
- `FileExistsError` raised by `create_file` / `create_directory` was swallowed into a generic `OSError`, so the documented behaviour (and the `except FileExistsError` in `core.py`) never worked.
- Every successful pattern (`mkdf 'a/{b,c}'`) ended with a red "Failed to create from pattern" panel (`Progress.update()` without a task id) although the files had been created.
- Pattern and plain-path modes exit with code 1 when a path cannot be created (they always exited 0).

### Changed
- `create_file` and `create_directory` now default to `overwrite=False`.

## [0.4.0] - 2026-12-29

### Fixed
- **Web UI was an empty shell**: all six themes hide `.tab-content` unless it also has `.active`, and no component set it, so every tab showed nothing. Found by opening the page in a real browser.
- Web UI: creating a project replaced an existing folder of the same name without asking (`overwrite=True`), and a pattern deleted existing folders and truncated existing files. Projects are now refused when they exist (explicit *Replace it* option) and patterns only create what is missing.
- Web UI: the Docker tab offered components MKDF cannot generate (springboot, aspnet, echo, ruby-rails, slim, static, kafka, caddy), the Templates tab used a hard-coded list and an API shape it did not understand, the `girly` theme pointed to a stylesheet that was renamed to `barbitch`, and the header always said v1.0.0.
- Web server: SQL echo is no longer written to the log.

### Added
- Web UI: choose the destination folder, set the backend/frontend/database/redis ports (the preview uses them), create the GitHub repository (public/private, organisation) like `--github`/`--org`, and a real History tab (with *Clear history*). Results are shown inline instead of `alert()` popups.
- `GET /api/options` (version, default folder, templates, Docker components, GitHub availability), `GET`/`DELETE /api/history`; the create endpoints accept `base_path`, `overwrite`, `ports`, `github`, `public`, `org`.
- Vue and Font Awesome are bundled (`static/vendor/`), so the page no longer needs a CDN.

### Tested
- Every tab, the six themes, the existing-project protection, ports, the GitHub step (with a fake `gh`) and the history were exercised in a real browser (headless Chromium): 24 checks, no console error, no failed request.

## [0.3.1] - 2026-12-29

### Fixed
- `mkdf web` without a sub-command now starts the web interface (like `mkdf web start`; `--port` and `--no-detach` work too). It used to fail with "Missing command" although the help announced it.
- React stacks: the dev server's hot-reload WebSocket now uses the port the browser really uses (`WDS_SOCKET_PORT`: the published port, or the Traefik one when routed). It used to try the container's own port 3000 and fail, so the page never reloaded on changes. Checked in a real browser, with and without Traefik: no console error.
- `mkdf --help`: the examples were glued together in one paragraph; they are now one per line, and `mkdf web` is described correctly.

### Tested
- Real browser (headless Chromium): every frontend (react, vue, svelte, angular, nextjs, nuxtjs) with FastAPI, Vue with every other backend (django, flask, express, gofiber, laravel, symfony), and React + FastAPI + Traefik all load and display `API status: ok`, with no failed request (so CORS works in a browser).

## [0.3.0] - 2026-12-29

### Changed
- Every generated Node image (react, vue, svelte, angular, nextjs, nuxtjs, express) now uses `node:22-alpine`; Node 18 and 20 are end-of-life. Checked with a real `docker compose up` for each frontend: HTTP 200 and `/api/health`.
- `mkdf create <name> laravel` (without Docker) now generates the same bootable Laravel 12 skeleton as the Docker backend (`composer install && php artisan serve`) instead of a broken stub. Checked with a real composer install and HTTP requests.

### Added
- Laravel + MongoDB: the PHP `mongodb` extension, the `mongodb/laravel-mongodb` package and a `mongodb` connection are set up when the stack contains MongoDB. Checked with a real stack (ping, insert and count).

### Fixed
- The MongoDB container never created its root user, so every backend using credentials in its connection URL failed with "Authentication failed". It now receives `MONGO_INITDB_ROOT_USERNAME`, `MONGO_INITDB_ROOT_PASSWORD` and `MONGO_INITDB_DATABASE`.

## [0.2.9] - 2026-12-29

### Changed
- Laravel is now a real, bootable project instead of a skeleton: `artisan`, `bootstrap/`, `routes/`, `public/index.php`, a random `APP_KEY`, served by `php -S` on port 8000 (was php-fpm on 9000, which nothing could reach). Traefik now routes it like the other backends.
- Laravel exposes `GET /api/health` and handles CORS through `CORS_ORIGINS` (`config/cors.php`).
- Laravel gets its `DB_*` settings from the root `.env` through docker-compose (PostgreSQL, MySQL, MariaDB), plus `REDIS_HOST` with Redis. The PDO MySQL and PostgreSQL drivers are installed.

## [0.2.8] - 2026-12-29

### Added
- `mkdf create ... --org NAME`: create the GitHub repository in an organisation (implies `--github`). The name is validated before anything is created. Guided mode and the interactive menu ask for the organisation (empty = your account).

## [0.2.7] - 2026-12-28

### Added
- Guided mode and interactive menu: when `gh` is missing, MKDF prints the install command for your system (it never installs anything); when `gh` is installed but not logged in, it offers to run `gh auth login` after you choose to create a repository.
- The `--github` error for a missing `gh` now includes the install command.

## [0.2.6] - 2026-12-28

### Added
- The interactive menu (template and Docker combo creators) now offers to create a GitHub repository after the project is created, like guided mode.

### Fixed
- The interactive menu no longer reports success, nor offers GitHub, when project creation failed.

## [0.2.5] - 2026-12-28

### Added
- `mkdf create ... --github [--public]`: create a GitHub repository for the new project (needs `git` and `gh`). Private by default; MKDF adds a `.gitignore` and `.env.example` (`.env` is ignored), commits `chore: initial commit from mkdf` and pushes with `gh repo create`. Guided mode offers it when `gh` is installed.

## [0.2.4] - 2026-12-28

### Added
- Symfony backend: CORS support (`CORS_ORIGINS`, preflight requests included) through a small event subscriber, so a generated frontend can call `/api/health`.

### Changed
- Web server: FastAPI `on_event("startup")` replaced by a lifespan handler, and the deprecated SQLModel `session.query()` by `session.exec(select(...))`. No behaviour change.

### Fixed
- `SyntaxWarning: invalid escape sequence` in the PHP templates (Laravel and Slim namespaces such as `\Http`): the backslashes are now escaped. They would have become syntax errors in a future Python. The generated files are unchanged.

## [0.2.3] - 2026-12-28

### Changed
- README (English, shown on PyPI) and `README_FR.md` rewritten for the current feature set; documentation rewritten in `docs/en/` and `docs/fr/` (installation, usage, Docker stacks, web UI, development).
- `mkdf web start` now runs the complete web interface (pages and API) on a free port, in the background by default (`--no-detach` to stay in the terminal). `--port` replaces `--back-port` / `--front-port`.
- A plain `mkdf` run no longer creates `~/.config/mkdf/web.db`.

### Fixed
- Brace expansion inserted a `/` after a prefix containing one: `'a/f_{1,2}.py'` gave `a/f_/1.py`. Expansion now matches bash.
- `mkdf web status` and `mkdf web stop` never saw the server (no PID file was written), and the Vue dev server failed with `vite: not found` on PyPI installs.
- Selecting `celery` without `redis` generated an invalid `docker-compose.yml`; `redis` is now added automatically.

## [0.2.2] - 2026-12-28

### Added
- `publish` GitHub Actions workflow: tests, builds and publishes to PyPI on `vX.Y.Z` tags using trusted publishing (no token stored).

### Changed
- Obsolete tests (targeting removed modules or a Flask server) replaced by `tests/test_cli.py` and `tests/test_web_api.py`.

### Fixed
- Web API: `/create_template` and `/create_docker` reported success even when project creation failed (unknown template or component).

## [0.2.1] - 2026-12-28

### Added
- `mkdf --version` / `-V` prints the installed version.

### Fixed
- The "Next steps" message after a Docker project now suggests `docker compose up -d` (Compose v2) instead of the legacy `docker-compose`.

## [0.2.0] - 2026-12-28

Focus: generate **Docker Compose stacks that run out of the box**. Every preset was
validated with `docker compose config` and most were run with a real `docker compose up`.

### Added
- Frontend-to-backend wiring: a browser-reachable API URL is baked into each frontend (Traefik host or published backend port); backends expose `GET /api/health` and read `CORS_ORIGINS`.
- CORS support for Express, Go Fiber and Django.
- Healthchecks for stateful services and `depends_on` with `condition: service_healthy`.
- Host-port allocation that avoids ports in use and ports reserved by Docker containers.
- Regression suite (284 tests, including `docker compose config` over 66 combinations) and a GitHub Actions workflow (Python 3.10 and 3.12).

### Changed
- Compose files are emitted with PyYAML instead of string concatenation.
- Compose project names are slugified.
- `rebuild_mkdf.sh` installs MKDF into its own virtualenv (PEP 668 safe).
- Traefik upgraded to v3.6 (v3.0 is incompatible with recent Docker engines); Laravel 12 / PHP 8.3; Go 1.25 for Go Fiber.
- Legacy changelog moved to `docs/changelog-legacy/`.
- Old tests that target removed modules are skipped (see `pyproject.toml`).

### Fixed
- Wrong internal ports and invalid YAML in generated compose files.
- Django and Flask with MongoDB.
- Frontends failing with `vite: not found` (bind mount hiding `node_modules`), and Laravel/Symfony `vendor` being hidden.
- Symfony, Go Fiber, Angular, Svelte and Nuxt templates that did not start.
- Grafana datasources YAML, Traefik port keys (`None:80`), port clashes for Loki/RabbitMQ/nginx.
- nginx `depends_on` and config volume pointing at non-existent paths.

## [0.1.2]
See [docs/changelog-legacy/CHANGELOG_0.1.1.txt](docs/changelog-legacy/CHANGELOG_0.1.1.txt) and the git history.

## C version (legacy)
Frozen at tag `v1.0.0-c`.

[Unreleased]: https://github.com/Noziop/mkdf/compare/v0.8.1...HEAD
[0.8.1]: https://github.com/Noziop/mkdf/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/Noziop/mkdf/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/Noziop/mkdf/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Noziop/mkdf/compare/v0.5.3...v0.6.0
[0.5.3]: https://github.com/Noziop/mkdf/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/Noziop/mkdf/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/Noziop/mkdf/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/Noziop/mkdf/compare/v0.4.4...v0.5.0
[0.4.4]: https://github.com/Noziop/mkdf/compare/v0.4.3...v0.4.4
[0.4.3]: https://github.com/Noziop/mkdf/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/Noziop/mkdf/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/Noziop/mkdf/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/Noziop/mkdf/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/Noziop/mkdf/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/Noziop/mkdf/compare/v0.2.9...v0.3.0
[0.2.9]: https://github.com/Noziop/mkdf/compare/v0.2.8...v0.2.9
[0.2.8]: https://github.com/Noziop/mkdf/compare/v0.2.7...v0.2.8
[0.2.7]: https://github.com/Noziop/mkdf/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/Noziop/mkdf/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/Noziop/mkdf/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/Noziop/mkdf/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/Noziop/mkdf/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/Noziop/mkdf/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/Noziop/mkdf/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/Noziop/mkdf/compare/v0.1.2...v0.2.0
