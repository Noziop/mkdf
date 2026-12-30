# MKDF – Make Directories and Files

![PyPI](https://img.shields.io/pypi/v/mkdf)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue)
![Poetry](https://img.shields.io/badge/poetry-managed-blue)
![FastAPI](https://img.shields.io/badge/fastapi-async-green)
![SQLite](https://img.shields.io/badge/sqlite-embedded-lightgrey)
![AGPL](https://img.shields.io/badge/license-AGPL-blue)
![Release](https://img.shields.io/github/v/release/Noziop/mkdf?include_prereleases)
![Issues](https://img.shields.io/github/issues/Noziop/mkdf)
![Cherish your git flow or perish](https://img.shields.io/badge/Cherish%20your%20gitflow-or%20perish-red)
![Survived rm -rf *](https://img.shields.io/badge/SURVIVED-rm%20--rf%20*-red)

[Français](https://github.com/Noziop/mkdf/blob/main/README_FR.md) · [Documentation](https://github.com/Noziop/mkdf/blob/main/docs/en/index.md) · [Changelog](https://github.com/Noziop/mkdf/blob/main/CHANGELOG.md)

---

> **One command to create them all,  
> one command to find all ports & subnet,  
> and in the docker-compose bind them.**

---

## Why mkdf?

**You're tired of boilerplate.**  
So was I.  
MKDF exists because we're done wasting life on project scaffolding.  
Folders, files, Docker stacks: all automated.

_TL;DR: Type, hit enter, and mkdf does in seconds what took you hours. No bs, no fluff, no time to waste._

---

## Install

```bash
pipx install mkdf      # recommended (isolated, works on PEP 668 systems like Ubuntu 24.04)
mkdf --version
```

Need Docker? Only to *run* the generated stacks: Docker Engine + Compose v2 (`docker compose`).
More options (pip in a venv, from source): [installation guide](https://github.com/Noziop/mkdf/blob/main/docs/en/installation.md).

---

## Quick start

```bash
mkdf                    # interactive menu, follow the prompts
mkdf create             # guided creation
mkdf web                # web interface in your browser (mkdf web stop to stop it)
mkdf --help
```

**One line** (brace expansion, then a Docker stack):

![MKDF on the command line](https://raw.githubusercontent.com/Noziop/mkdf/main/docs/assets/cli.gif)

**Guided mode** (`mkdf create`):

![MKDF guided mode](https://raw.githubusercontent.com/Noziop/mkdf/main/docs/assets/guided.gif)

**Web interface** (`mkdf web`):

![MKDF web interface](https://raw.githubusercontent.com/Noziop/mkdf/main/docs/assets/web.gif)

### A full stack in one line

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
cd my-stack
docker compose up -d
```

You get a `docker-compose.yml`, a `backend/` and a `frontend/` that already talk to each other:

- free host ports and a free subnet are found for you (ports reserved by stopped Docker containers are skipped too);
- the frontend knows the real URL of the API and displays `GET /api/health`;
- the backend allows the frontend origin (CORS) and exposes `/api/health`;
- databases have healthchecks and the backend waits for them (`depends_on: service_healthy`);
- with Traefik, everything is served on `http://my-stack.localhost:<port>` (`/api` goes to the backend).

Want a safety net while you code? Add `--git`: a local git repository with an initial commit, no GitHub needed.

Want it on GitHub too? Add `--github` (private repo; `--public` for a public one; `--org name` for an organisation): MKDF runs `git init`, commits and pushes through the `gh` CLI.

Pick your own ports if you want:

```bash
mkdf create my-stack docker fastapi vue redis traefik --backend-port 8080 --frontend-port 3000
```

### Brace expansion

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'      # quote it: mkdf expands it itself
tree my-app
```

Nothing that already exists is overwritten: an existing folder or file is reported (`[SKIP]`) and left untouched, so a pattern can be run again safely. Add `--force` (or `-f`) to replace it on purpose (an existing folder is then deleted with its content).

### Single templates

```bash
mkdf create my-api fastapi        # flask, express, django, laravel, slim ...
mkdf create my-site vue           # react, nextjs, nuxtjs, angular, svelte ...
mkdf create notes simple          # static, low_level
```

---

## What can go in a Docker stack?

| Kind | Components |
|---|---|
| Backends | `fastapi`, `flask`, `django`, `express`, `gofiber`, `symfony`, `laravel` |
| Frontends | `react`, `vue`, `nextjs`, `nuxtjs`, `angular`, `svelte` |
| Databases | `postgresql`, `mysql`, `mariadb`, `mongodb` |
| Cache / queue | `redis`, `rabbitmq`, `celery` (adds `redis` automatically) |
| Proxy | `traefik`, `nginx` |
| Monitoring | `prometheus`, `grafana`, `loki`, `promtail` |

Details, ports and wiring rules: [Docker stacks](https://github.com/Noziop/mkdf/blob/main/docs/en/docker-stacks.md).

---

## Status (v0.4.x)

- **Tested for real** (`docker compose up`, HTTP checks): FastAPI, Flask, Django, Express, Go Fiber, Symfony and Laravel backends; React, Vue, Next.js, Nuxt, Angular and Svelte frontends; PostgreSQL, MySQL/MariaDB and MongoDB; Traefik, Prometheus, Grafana, Loki. The generated pages were also checked in a real browser (headless Chromium).
- **Tested on every commit** (CI): a matrix of 66 stack combinations goes through `docker compose config`, plus unit and end-to-end tests of the CLI and the web API.
- **Known limits**:
  - `laravel` is a minimal Laravel 12 app on PHP's built-in server (PostgreSQL, MySQL, MariaDB, MongoDB).
  - The generated apps are development setups: random secrets per project, data services bound to `127.0.0.1`, `DEBUG=true`. Do not deploy them as is.
  - The web UI is in beta (CLI first): see [Web UI](https://github.com/Noziop/mkdf/blob/main/docs/en/web-ui.md).
  - Not verified yet: database queries from the generated apps (checked for Laravel only).
- **Next**: plugin system. PRs welcome.

---

## Documentation

- [Installation](https://github.com/Noziop/mkdf/blob/main/docs/en/installation.md)
- [Usage (CLI, templates, brace expansion)](https://github.com/Noziop/mkdf/blob/main/docs/en/usage.md)
- [Docker stacks](https://github.com/Noziop/mkdf/blob/main/docs/en/docker-stacks.md)
- [Web UI](https://github.com/Noziop/mkdf/blob/main/docs/en/web-ui.md)
- [Development & releases](https://github.com/Noziop/mkdf/blob/main/docs/en/development.md)
- [Mantra](https://github.com/Noziop/mkdf/blob/main/docs/mantra_en.md)

---

## Contribution & Feedback

- Bugs or ideas? [Open an issue](https://github.com/Noziop/mkdf/issues).
- Use. Break. Contribute. PR. Fork. Yell. See [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md).
- This is a tool *from a dev for devs*.  
  Feedback welcome (I'm done with solo rants).

---

## License

[GNU AGPL v3.0](https://github.com/Noziop/mkdf/blob/main/LICENSE) — Free as in freedom, not as in SaaS-taking.  
Commercial/SaaS use? [license@buildme.it](mailto:license@buildme.it)

---

> **Get shit done. Fast. Survive your next rm -rf.  
> mkdf — built by the person who needed it most.**
