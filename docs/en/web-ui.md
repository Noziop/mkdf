# Web UI

MKDF ships a browser interface and its API. It covers the same actions as the CLI, in four tabs:

- **Pattern Creator**: create folders and files from a brace pattern, with a live preview (optionally with a git or GitHub repository, see below).
- **Templates**: create a project from a template (the list comes from the server).
- **Docker Combos**: pick components, optionally set the ports, preview the generated `docker-compose.yml`, create the stack.
- **History**: the projects created from the interface, with their location.

Templates and Docker components are listed from what MKDF really generates (the same list as the CLI). The page works offline: Vue and the icons are bundled (only the theme fonts come from Google Fonts and fall back to a system font without a network). Six themes are available.

> **Status: beta.** Every tab and theme was checked in a real browser, but the CLI remains the most complete tool.

## Run the interface

```bash
mkdf web                       # same as `mkdf web start`
mkdf web start --port 9600     # choose the port (the next free one is used if it is busy)
mkdf web start --no-detach     # run in this terminal, Ctrl+C to stop
mkdf web status                # PID and URL
mkdf web stop
```

`stop` and `status` only act on a process that really is the MKDF server: a leftover PID file (crash, reboot) whose number now belongs to another program is ignored and removed, and that program is never signalled.

Then open the URL printed by `start` (by default <http://localhost:9500>). The background server writes its log to `~/.config/mkdf/web.log`.

The default port comes from `web_port_start` in `~/.config/mkdf/config.json` (see [Usage](usage.md#configuration)).

## Using the forms

- **Create in folder**: where the project is created. The field is pre-filled with the last folder used from the interface, or the folder where `mkdf web` was started. It must exist and be writable.
- **Existing projects are protected.** If the folder already exists, creation is refused. Tick *Replace it if it already exists* to delete and recreate it (a warning is shown).
- **Patterns never overwrite.** Existing folders are kept and existing files are left untouched; the result says how many items were skipped.
- **Ports** (Docker tab, optional): backend, frontend, database, redis. Empty means the first free port from the default. Values must be between 1024 and 65535 and different from each other; the preview uses them.
- **Git and GitHub in the Pattern Creator**: the same boxes are available, with one rule: a pattern has no project folder of its own, so the pattern must live inside **one new top-level folder** (`my-app/{src/,docs/}`). The repository is created in that folder, never in the folder you chose. A pattern with several top-level folders, only files, `..`, or a folder that already exists is refused before anything is created, so nothing that was already there can be committed or pushed by accident.
- **Local git repository** (Templates and Docker tabs): *Initialise a local git repository*, the same as `--git` ([details](usage.md#a-local-git-repository)): `.gitignore`, `.env.example` and an initial commit, so you can go back while you code. It only needs `git` (disabled with an explanation otherwise) and is hidden when you tick GitHub, which already includes it.
- **GitHub** (Templates and Docker tabs): *Create a GitHub repository*, with *Public* and an *Organisation* (empty = your own account). Same behaviour as `--github`, `--public`, `--org` ([details](usage.md#publish-to-github)). The option is disabled with an explanation when `gh` is not installed or not logged in (run `gh auth login` in a terminal, then reload the page). If the GitHub step fails, the project is kept and the message says why.
- **History** lists what was created from the interface. *Clear history* removes the list only, never a project.

## API endpoints

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/api/options` | | Version, default folder, templates, Docker components, git and GitHub availability |
| GET | `/api/themes` | | Available themes |
| GET | `/api/templates` | | Available templates (without Docker), by group |
| GET | `/api/history` | | Recent creations (`?limit=`) |
| DELETE | `/api/history` | | Clears the list |
| POST | `/preview_pattern` | `{"pattern": "app/{src,docs}"}` | Expanded paths |
| POST | `/create_pattern` | `{"pattern": "...", "base_path": "..."}` | Creates the missing ones |
| POST | `/create_template` | `{"project_name": "x", "template_type": "fastapi", "base_path": "...", "overwrite": false, "github": false, "public": false, "org": ""}` | Creates a template project |
| POST | `/preview_docker_compose` | `{"components": ["fastapi", "vue"], "ports": {"backend": 8800}, "project_name": "x"}` | The generated `docker-compose.yml` |
| POST | `/create_docker` | `{"project_name": "x", "components": [...], "ports": {...}, "base_path": "...", "overwrite": false, "github": false}` | Creates a stack |

`base_path` is optional (default: the folder where the server runs). Every create/preview endpoint answers `{"success": true|false, ...}`; when `github` was requested, the answer also carries `github: {success, message}`.

uvicorn listens on `127.0.0.1` by default. The server can create files wherever its process can write, so do not expose it on a network.
