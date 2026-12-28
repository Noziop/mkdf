# Web UI (experimental)

MKDF ships a small browser interface and its API. It covers the same three actions as the CLI: create folders/files from a brace pattern (with a preview), create a template project, and create a Docker stack (with a `docker-compose.yml` preview).

> **Status: experimental.** The interface works, but the `mkdf web` command is still being reworked (see below). Prefer the CLI for real work.

## Run the interface

The complete interface (pages + API) is the FastAPI app `mkdf.web.server:app`. With the package installed:

```bash
python -m uvicorn mkdf.web.server:app --port 9500
```

With a pipx install, use the Python of the MKDF environment: `~/.local/share/pipx/venvs/mkdf/bin/python -m uvicorn mkdf.web.server:app --port 9500` (the exact folder depends on your pipx setup, see `pipx environment`). uvicorn is already a dependency of MKDF.

Then open <http://localhost:9500>. Projects are created relative to the directory where the server was started.

## `mkdf web` command

```bash
mkdf web start --back-port 9500 --front-port 3000
mkdf web status
mkdf web stop
```

`mkdf web start` starts a minimal API on the backend port and tries to launch a Vite development server for a separate Vue app. That second part only works in a source checkout after `npm install` in `src/mkdf/web/frontend`; with a PyPI install it fails with `vite: not found`. `mkdf web status` and `mkdf web stop` rely on a PID file that `start` does not write yet, so they report "not running". Fixing `mkdf web` to start the complete interface is on the roadmap.

## API endpoints

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/api/themes` | | Available themes |
| GET | `/api/templates` | | Available templates (without Docker) |
| POST | `/preview_pattern` | `{"pattern": "app/{src,docs}"}` | Expanded paths |
| POST | `/create_pattern` | `{"pattern": "..."}` | Creates them |
| POST | `/create_template` | `{"project_name": "x", "template_type": "fastapi"}` | Creates a template project |
| POST | `/preview_docker_compose` | `{"components": ["fastapi", "vue"]}` | The generated `docker-compose.yml` |
| POST | `/create_docker` | `{"project_name": "x", "components": [...]}` | Creates a stack |

Every create/preview endpoint answers `{"success": true|false, ...}`.

uvicorn listens on `127.0.0.1` by default. The server can create files wherever its process can write, so do not expose it on a network.
