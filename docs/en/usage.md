# Usage

```text
mkdf [OPTIONS] COMMAND [ARGS]...
```

| Command | What it does |
|---|---|
| `mkdf` or `mkdf -i` | Interactive menu |
| `mkdf create` | Guided creation (prompts) |
| `mkdf create NAME TEMPLATE [COMPONENTS...]` | Expert mode, one line |
| `mkdf PATTERN...` | Create folders and files from paths / brace patterns |
| `mkdf web ...` | Web interface, see [Web UI](web-ui.md) |
| `mkdf --version`, `-V` | Print the version |

## Single templates

```bash
mkdf create my-api fastapi
mkdf create my-site vue
mkdf create notes simple
```

| Category | Templates |
|---|---|
| Backend API | `fastapi`, `flask`, `django`, `express`, `laravel`, `slim` |
| Frontend SPA | `react`, `vue`, `nextjs`, `nuxtjs`, `angular`, `svelte` |
| Static / minimal | `simple` (a README), `static` (an `index.html`), `low_level` (C: `Makefile` + `src/main.c`) |

## Docker stacks

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
```

The word `docker` after the project name switches to stack mode; the following words are the components. Full catalog and behaviour: [Docker stacks](docker-stacks.md).

## Options of `mkdf create`

| Option | Meaning |
|---|---|
| `-f`, `--force` | Overwrite an existing project directory **(its content is deleted)** without asking |
| `-v`, `--verbose` | Verbose output |
| `--backend-port N` | Host port of the backend |
| `--frontend-port N` | Host port of the frontend |
| `--db-port N` | Host port of the database |
| `--redis-port N` | Host port of Redis |
| `--prometheus-port N`, `--grafana-port N` | Host ports of Prometheus / Grafana |
| `--traefik-port N`, `--traefik-https-port N`, `--traefik-dashboard-port N` | Traefik ports |
| `--subnet CIDR` | Docker network subnet (a free one is chosen if omitted) |

A port you give is used if it is free; otherwise MKDF takes the next free one. If the project directory already exists and you did not pass `--force`, MKDF asks for confirmation twice before deleting it.

## Brace expansion

MKDF expands braces itself, so patterns work in shells without brace expansion (`sh`, `dash`), in quoted form, in the interactive mode and in the web UI.

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'     # quoted: expanded by mkdf, not by your shell
mkdf 'img/{1..3}.png'                           # numeric and letter ranges: 1..3, a..c
```

Rules of thumb:

- A path ending in a file name with an extension (or a dot-file) creates a **file**; anything else creates a **directory**.
- Nested groups and several groups per path are supported.
- Known difference from bash: when a literal prefix that already contains a `/` is directly followed by text and a brace group (for example `'a/f_{1,2}.py'`), MKDF inserts a `/` before the group. Put the file name in the group (`'a/{f_1,f_2}.py'`) or let your shell expand the braces.

## Configuration

Optional file `~/.config/mkdf/config.json`; it only needs the keys you want to change. Defaults:

| Key | Default | Meaning |
|---|---|---|
| `default_project_path` | `~/projects` | Where guided mode proposes to create projects |
| `preferred_templates` | `{"backend": "fastapi", "frontend": "vue", "fullstack": "nextjs"}` | Used by `mkdf create NAME preferred` |
| `web_port_start` | `9500` | First port tried by the web UI |
| `enable_logging`, `log_level` | `true`, `"INFO"` | Logging |

## Where are projects created?

In expert mode: in the current directory, as `./NAME`. Guided and interactive modes ask for a location.
