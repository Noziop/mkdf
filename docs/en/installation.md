# Installation

## Requirements

- Python **3.10 or newer**
- To *run* generated Docker stacks: Docker Engine and **Docker Compose v2** (the `docker compose` command, not the old `docker-compose`)
- Optional, for `--github`: `git` and the [GitHub CLI](https://cli.github.com/) (`gh`), logged in with `gh auth login`
- Node.js / npm is **not** needed on your machine: the frontends are built and run inside containers.

## Recommended: pipx

```bash
pipx install mkdf
mkdf --version
```

pipx installs MKDF in its own virtual environment and puts `mkdf` on your `PATH`.
On Debian/Ubuntu: `sudo apt install pipx && pipx ensurepath`.

Upgrade: `pipx upgrade mkdf`. Uninstall: `pipx uninstall mkdf`.

If a release was published a few minutes ago, pipx may answer that you already have the latest version: its pip keeps the package index in a cache. Bypass it:

```bash
pipx upgrade --pip-args="--no-cache-dir" mkdf
mkdf --version
```

If the web interface was running, restart it so it uses the new code: `mkdf web stop`, then `mkdf web`.

## pip in a virtual environment

Recent Linux distributions (Ubuntu 24.04, Debian 12...) refuse `pip install` outside a virtual environment (PEP 668, "externally-managed-environment"). Use a venv:

```bash
python3 -m venv ~/.local/share/mkdf/venv
~/.local/share/mkdf/venv/bin/pip install mkdf
ln -s ~/.local/share/mkdf/venv/bin/mkdf ~/.local/bin/mkdf
```

## From source

```bash
git clone https://github.com/Noziop/mkdf.git
cd mkdf
poetry install
poetry run mkdf --version
```

`./rebuild_mkdf.sh` rebuilds the package and installs it into `~/.local/share/mkdf/venv` with a symlink in `~/.local/bin`. See [Development](development.md).

## Files MKDF creates on your machine

| Path | Purpose |
|---|---|
| `~/.config/mkdf/config.json` | Your settings (optional, see [Usage](usage.md#configuration)) |
| `~/.config/mkdf/web.db` | SQLite database of the web UI: theme, last folder used and history of created projects (created when the web server runs) |
| `~/.config/mkdf/web.pid`, `web.log` | PID/port and log of the background web server (`mkdf web start`) |

Nothing else is written outside the project directories you ask for.
