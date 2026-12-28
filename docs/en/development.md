# Development

## Setup

```bash
git clone https://github.com/Noziop/mkdf.git
cd mkdf
poetry install --with dev
poetry run mkdf --version
```

## Tests

```bash
poetry run pytest                 # whole suite
poetry run pytest -m "not docker" # skip the tests that call `docker compose config`
poetry check --lock               # poetry.lock must match pyproject.toml
```

| File | What it checks |
|---|---|
| `tests/test_fs.py`, `test_brace_expansion*.py` | Brace expansion, file/dir detection |
| `tests/test_naming_and_ports.py` | Project-name slugs, port allocation |
| `tests/test_docker_compose.py` | Compose content: ports, healthchecks, volumes, wiring, nginx |
| `tests/test_templates.py` | Generated files parse (JSON, Python, YAML) for every backend/database pair |
| `tests/test_compose_matrix.py` | 66 combinations through `docker compose config -q` (marker `docker`) |
| `tests/test_cli.py` | CLI end to end (Typer runner, temporary directories) |
| `tests/test_web_api.py` | FastAPI endpoints (TestClient, isolated home) |

The tests never run containers: the real `docker compose up` checks are manual because frontends need a long `npm install`.

CI (`.github/workflows/ci.yml`) runs the suite on Python 3.10 and 3.12 and checks the lock file.

## Layout

```text
src/mkdf/
├── main.py, cli/            # entry point, Typer app, interactive & guided modes
├── core.py, fs/             # creation from patterns and templates, brace expansion
├── config/                  # ~/.config/mkdf/config.json
├── templates/
│   ├── factories/           # docker_factory (assembly), backend/frontend/database/infrastructure factories
│   └── docker/
│       ├── ports.py, healthchecks.py, naming.py, registry.py
│       └── services/{backends,frontends,databases,infrastructure}/
└── web/                     # FastAPI server and static UI
```

## Adding a service

1. Create `src/mkdf/templates/docker/services/<kind>/<name>.py` (copy a similar service).
2. Register it in the matching factory (`backend_factory.py`, ...) and in `EnvFactory.DOCKER_COMPONENT_CATEGORIES`.
3. Declare its container port in `docker/ports.py` (`SERVICE_PORTS`) and, for databases, its healthcheck in `docker/healthchecks.py`.
4. Add it to the tests: the matrix in `tests/test_compose_matrix.py` and a file-validity check in `tests/test_templates.py`.
5. Run a real `docker compose up` once and check the HTTP answer. Frontends read the API URL from the `__MKDF_API_URL__` placeholder, which the factory replaces after ports are allocated.

## Commits and branches

[Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`. One logical change per commit. Work on a branch, open a pull request to `main`, wait for green CI, merge with a merge commit.

## Releasing

1. Move the "Unreleased" entries of `CHANGELOG.md` under a new `[X.Y.Z] - date` heading and update the compare links.
2. Bump `version` in `pyproject.toml`.
3. Open a PR (`chore(release): X.Y.Z`), wait for CI, merge.
4. Tag the merge commit: `git tag -a vX.Y.Z -m "MKDF X.Y.Z" <sha> && git push origin vX.Y.Z`.
5. The tag triggers `.github/workflows/publish.yml`: tests, check that the tag matches the version, build, publish to PyPI through trusted publishing (no token).
6. Create the GitHub release from the changelog text.

`./rebuild_mkdf.sh` rebuilds the package locally and installs it in `~/.local/share/mkdf/venv` (symlink `~/.local/bin/mkdf`).
