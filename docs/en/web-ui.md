# Web UI (experimental)

MKDF ships a small browser interface and its API. It covers the same three actions as the CLI: create folders/files from a brace pattern (with a preview), create a template project, and create a Docker stack (with a `docker-compose.yml` preview).

> **Status: experimental.** The interface works, but expect rough edges. Prefer the CLI for real work.

## Run the interface

```bash
mkdf web start                 # background server on the first free port from 9500
mkdf web start --port 9600     # choose the port (the next free one is used if it is busy)
mkdf web start --no-detach     # run in this terminal, Ctrl+C to stop
mkdf web status                # PID and URL
mkdf web stop
```

Then open the URL printed by `start` (by default <http://localhost:9500>). The background server writes its log to `~/.config/mkdf/web.log`. Projects are created relative to the directory where `mkdf web start` was run.

The default port comes from `web_port_start` in `~/.config/mkdf/config.json` (see [Usage](usage.md#configuration)).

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
