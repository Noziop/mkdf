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

The standalone `laravel` template (no Docker) is a minimal Laravel 12 project that boots: `cd my-api && composer install && php artisan serve`, then open `http://localhost:8000/api/health`.

## Docker stacks

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
```

The word `docker` after the project name switches to stack mode; the following words are the components. Full catalog and behaviour: [Docker stacks](docker-stacks.md).

## Options of `mkdf create`

| Option | Meaning |
|---|---|
| `-f`, `--force` | Overwrite an existing project directory **(its content is deleted)** without asking |
| `-v`, `--verbose` | Show internal details (free ports and subnet found); same as `MKDF_LOG_LEVEL=INFO` for this run |
| `--backend-port N` | Host port of the backend |
| `--frontend-port N` | Host port of the frontend |
| `--db-port N` | Host port of the database |
| `--redis-port N` | Host port of Redis |
| `--prometheus-port N`, `--grafana-port N` | Host ports of Prometheus / Grafana |
| `--traefik-port N`, `--traefik-https-port N`, `--traefik-dashboard-port N` | Traefik ports |
| `--subnet CIDR` | Docker network subnet (a free one is chosen if omitted) |
| `--git` | Initialise a local git repository with an initial commit (no GitHub, no `gh` needed), see [below](#a-local-git-repository) |
| `--github` | Also create a GitHub repository for the project, see [below](#publish-to-github) |
| `--public` | With `--github`: public repository (private by default) |
| `--org NAME` | Create the repository in the GitHub organisation `NAME` instead of your account (implies `--github`) |

Port options accept 1024 to 65535 and `--subnet` an IPv4 network with its prefix (`172.20.0.0/16`); anything else is refused before anything is created (exit code 2). A Docker stack needs at least one component. Unbalanced braces in a pattern (`mkdf 'a/{b,c'`) are an error, not a partial creation.

A port you give is used if it is free; otherwise MKDF takes the next free one. If the project directory already exists and you did not pass `--force`, MKDF asks for confirmation twice before deleting it.

## A local git repository

```bash
mkdf create my-stack docker fastapi vue postgresql --git
```

MKDF adds a `.gitignore` (unless you have one) and a `.env.example` copy of the `.env` (the `.env` itself is git-ignored), then runs `git init -b main` and commits `chore: initial commit from mkdf`. Only `git` is needed (your `user.name` / `user.email` must be set). You get a point to go back to while you code: `git restore .` discards uncommitted changes, `git log` / `git revert` undo commits. If the folder is already a git repository, nothing is changed and MKDF reports it.

In guided mode and the interactive menu, MKDF offers a local repository when you do not create a GitHub one (or when `gh` is not installed). `--github` already includes this step, so `--git` is not needed with it.

## Publish to GitHub

```bash
mkdf create my-stack docker fastapi vue postgresql --github          # private repository
mkdf create my-stack docker fastapi vue postgresql --github --public
mkdf create my-stack docker fastapi vue postgresql --org my-company   # in an organisation (implies --github)
```

After the project is generated, MKDF:

1. checks that `git` and the [GitHub CLI](https://cli.github.com/) (`gh`) are installed and that you are logged in (`gh auth login`);
2. adds a `.gitignore` (unless you have one) and, if the project has a `.env`, a `.env.example` copy. **`.env` itself is git-ignored** so local configuration is not pushed;
3. runs `git init -b main` and makes the commit `chore: initial commit from mkdf` (your git `user.name` / `user.email` must be set);
4. runs `gh repo create <name> --private|--public --source . --remote origin --push`.

The repository is created under your own GitHub account, or under the organisation given with `--org` (you need the right to create repositories there; the name is checked before anything is created, and in guided mode and the menu MKDF asks for the organisation, empty meaning your account). It is named after the project (characters GitHub does not accept become `-`). In guided mode (`mkdf create`) and in the interactive menu (template and Docker combo creators), MKDF asks the question after the project is created, only when `gh` is installed and the creation succeeded.

If `gh` is not installed, MKDF never installs it: it only prints the install command for your system (`brew`, `apt`, `dnf`, `pacman`, `winget`...) or a link to https://cli.github.com/. If `gh` is installed but you are not logged in, the guided mode and the interactive menu offer to run `gh auth login` for you once you answer yes to creating a repository (with `--github`, the error tells you to run it yourself). MKDF never reads or stores your credentials.

If a step fails (not logged in, name already taken, no git identity...), the generated project is kept, the error is printed and `mkdf` exits with code 1. A directory that is already a git repository is never touched.

## Brace expansion

MKDF expands braces itself, so patterns work in shells without brace expansion (`sh`, `dash`), in quoted form, in the interactive mode and in the web UI.

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'     # quoted: expanded by mkdf, not by your shell
mkdf 'img/{1..3}.png'                           # numeric and letter ranges: 1..3, a..c
```

Rules of thumb:

- A path ending in a file name with an extension (or a dot-file) creates a **file**, and so do well-known files without extension (`Makefile`, `Dockerfile`, `LICENSE`, `README`, `Procfile`, `CODEOWNERS`... in any case); anything else creates a **directory**. Add a trailing `/` to force a directory.
- Nested groups and several groups per path are supported.
- Expansion follows bash: text before and after a group is concatenated as is, no separator is ever added (`'a/f_{1,2}.py'` gives `a/f_1.py` and `a/f_2.py`).
- **Nothing that already exists is touched.** An existing folder or file is reported (`[SKIP] ... already exists`) and left as it is, so a pattern can be run again safely and a typo never wipes anything. The same applies to a plain path (`mkdf notes.txt`) and in the interactive mode. Add `--force` (or `-f`) to really replace what exists: files are emptied and **existing folders are deleted with their content**, then recreated.
- Exit code: `0` when everything was created or already there, `1` when something could not be created: a path, an unknown template or component, a refused replacement.

`--force` never deletes the folder you are standing in or one of its parents, your home folder, or `/` (`mkdf create . app --force` is refused, symlinks are resolved first). Create the project in a new sub-folder instead.

## Configuration

MKDF only prints warnings and errors. To see the internal details (free ports found, Docker subnet), set `MKDF_LOG_LEVEL=INFO` (or `DEBUG`) in the environment.

Optional file `~/.config/mkdf/config.json`; it only needs the keys you want to change. Defaults:

| Key | Default | Meaning |
|---|---|---|
| `default_project_path` | `~/projects` | Where guided mode proposes to create projects |
| `preferred_templates` | `{"backend": "fastapi", "frontend": "vue", "fullstack": "nextjs"}` | Used by `mkdf create NAME preferred` |
| `web_port_start` | `9500` | First port tried by the web UI |
| `console_log_level` | `"WARNING"` | Log level printed in the terminal (settings menu, option 7). `MKDF_LOG_LEVEL` and `--verbose` take priority |

The file only keeps the values that differ from the defaults. If it is not valid JSON, MKDF moves it to `config.json.bad`, tells you, and uses the defaults instead of overwriting it later.

## Where are projects created?

In expert mode: in the current directory, as `./NAME`. Guided and interactive modes ask for a location.
