

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlmodel import SQLModel, Field, Session, create_engine, select
from pathlib import Path
import os
import shutil
from typing import Optional, List
from datetime import datetime

# --- Database Setup ---
DB_PATH = Path.home() / ".config" / "mkdf" / "web.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DB_PATH}"
engine = create_engine(DATABASE_URL, echo=False)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

# --- FastAPI Models ---
class WebConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    theme: str = "dark"
    preferred_templates: str = ""
    last_project_path: str = ""

class ProjectHistory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    template: str
    created_at: datetime
    path: str

# --- FastAPI App ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: make sure the SQLite tables exist (nothing to clean up on shutdown)
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)


# --- Dependency ---
def get_db():
    with Session(engine) as session:
        yield session

# --- API Endpoints ---
@app.get("/api/themes")
async def get_themes():
    return {
        "artistic": ["8bit", "barbitch", "cyberpunk", "dark", "light", "manga"],
        "seasonal": [],
        "mood": []
    }

@app.post("/api/config/theme")
async def set_theme(theme: str, db: Session = Depends(get_db)):
    config = db.exec(select(WebConfig)).first()
    if not config:
        config = WebConfig(theme=theme)
        db.add(config)
    else:
        config.theme = theme
    db.commit()
    db.refresh(config)
    return {"message": f"Theme set to {theme}"}

# --- Preserve existing functionality ---
from ..core import create_from_template
from ..templates.template_factory import TemplateFactory
from ..templates.docker.registry import get_service
from ..templates.factories.docker_factory import DockerComposeFactory
from ..templates.factories.env_factory import EnvFactory
from ..fs.brace_expansion import brace_expand
from ..fs.fs_utils import is_path_safe
from ..fs.path_analyzer import is_file_path
from .. import github as gh

PORT_ROLES = ("backend", "frontend", "database", "redis")


def _version() -> str:
    from importlib.metadata import version, PackageNotFoundError
    try:
        return version("mkdf")
    except PackageNotFoundError:
        return "dev"


def _docker_components() -> dict:
    """The Docker components the generator really supports, by category (same list as the CLI)."""
    groups, seen = {}, set()
    for category, names in EnvFactory.DOCKER_COMPONENT_CATEGORIES.items():
        usable = []
        for name in names:
            try:
                get_service(name)
            except ValueError:
                continue
            if name in seen:  # "Fullstack" repeats backends: one checkbox per component
                continue
            seen.add(name)
            usable.append(name)
        if usable:
            groups[category] = usable
    return groups


def _default_base_path() -> str:
    """Pre-filled directory of the forms: the last one used from the interface if it still exists, else where the server runs."""
    try:
        create_db_and_tables()
        with Session(engine) as db:
            config = db.exec(select(WebConfig)).first()
            if config and config.last_project_path and Path(config.last_project_path).is_dir():
                return config.last_project_path
    except Exception:
        pass
    return os.getcwd()


def _remember(base_path: str, name: str, template: str, path: str) -> None:
    """Keep the directory and add the project to the history (best effort: never fails a creation)."""
    try:
        create_db_and_tables()
        with Session(engine) as db:
            config = db.exec(select(WebConfig)).first()
            if not config:
                config = WebConfig(last_project_path=base_path)
            config.last_project_path = base_path
            db.add(config)
            db.add(ProjectHistory(name=name, template=template, created_at=datetime.now(), path=path))
            db.commit()
    except Exception:
        pass


class RequestError(Exception):
    """A request the user can fix: reported as {"success": false, "message": ...}."""


def _base_path(data: dict) -> str:
    raw = (data.get("base_path") or "").strip()
    # without base_path (API clients, older pages) the server's own directory is used, as before;
    # the interface pre-fills the form with the last directory used (see /api/options)
    base = Path(os.path.expanduser(raw)).resolve() if raw else Path(os.getcwd())
    if not is_path_safe(str(base)):
        raise RequestError(f"{base} is a system directory; choose another location.")
    if not base.is_dir():
        raise RequestError(f"{base} is not an existing directory.")
    if not os.access(base, os.W_OK):
        raise RequestError(f"{base} is not writable.")
    return str(base)


def _project_name(data: dict) -> str:
    name = (data.get("project_name") or "").strip()
    if not name:
        raise RequestError("Enter a project name.")
    if "/" in name or "\\" in name or name in (".", ".."):
        raise RequestError("The project name must be a single folder name (no slash).")
    return name


def _port_config(data: dict) -> dict:
    ports = {}
    for role, value in (data.get("ports") or {}).items():
        if value in (None, ""):
            continue
        if role not in PORT_ROLES:
            raise RequestError(f"Unknown port setting '{role}'.")
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise RequestError(f"The {role} port must be a number.")
        if not 1024 <= number <= 65535:
            raise RequestError(f"The {role} port must be between 1024 and 65535.")
        ports[role] = number
    values = list(ports.values())
    if len(values) != len(set(values)):
        raise RequestError("Two services cannot use the same port.")
    return ports


def _init_git(data: dict, full_path: str) -> dict:
    """Optional local git repository (no GitHub): a point to go back to while coding."""
    if not data.get("git"):
        return {}
    try:
        gh.init_repository(full_path)
    except gh.GithubError as e:
        return {"github": {"success": False, "message": f"Git step failed: {e}"}}
    return {"github": {"success": True, "message": "Local git repository created with an initial commit."}}


def _publish(data: dict, full_path: str, name: str) -> dict:
    """Optional GitHub step after a successful creation; its failure never undoes the project."""
    if not data.get("github"):
        return _init_git(data, full_path)
    try:
        gh.publish_to_github(full_path, name, bool(data.get("public")), (data.get("org") or "").strip() or None)
    except gh.GithubError as e:
        return {"github": {"success": False, "message": f"GitHub step failed: {e}"}}
    kind = "public" if data.get("public") else "private"
    return {"github": {"success": True, "message": f"GitHub repository created and pushed ({kind})."}}


def _create_project(data: dict, template: str, components=None, ports=None) -> dict:
    try:
        name = _project_name(data)
        base = _base_path(data)
        target = Path(base) / name
        overwrite = bool(data.get("overwrite"))
        if target.exists() and not overwrite:
            raise RequestError(f"'{name}' already exists in {base}. Tick 'Replace it if it exists' to overwrite it.")
        ok = create_from_template(name, template, components, base_path=base, port_config=ports or None, overwrite=overwrite)
        if not ok:
            return {"message": f"Could not create project '{name}' from '{template}'.", "success": False}
    except RequestError as e:
        return {"message": str(e), "success": False}
    except ValueError as e:
        return {"message": f"Error: {e}", "success": False}
    except Exception as e:
        return {"message": f"An unexpected error occurred: {e}", "success": False}
    _remember(base, name, template if not components else f"{template}: {' '.join(components)}", str(target))
    extra = _publish(data, str(target), name)
    label = f"Successfully created project '{name}' in {base}."  # the git/GitHub outcome is shown separately
    return {"message": label, "success": True, "path": str(target), **extra}


@app.get("/api/options")
async def get_options():
    """Everything the interface needs to build its forms (nothing is hard-coded in the page)."""
    factory = TemplateFactory()
    templates = {k: v for k, v in factory.get_all_templates().items() if k != "docker" and v}
    return {
        "version": _version(),
        "default_base_path": _default_base_path(),
        "templates": templates,
        "docker_components": _docker_components(),
        "git": {"available": shutil.which("git") is not None},
        "github": {"available": gh.gh_available(), "authenticated": gh.gh_authenticated(),
                   "install_hint": gh.install_hint()},
    }


@app.get("/api/templates")
async def get_templates():
    """Get available templates from factories"""
    try:
        factory = TemplateFactory()
        templates = factory.get_all_templates()

        return {json_key: templates[json_key] for json_key in templates.keys() if json_key != 'docker'}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching templates: {e}")


@app.get("/api/history")
async def get_history(limit: int = 50):
    create_db_and_tables()
    with Session(engine) as db:
        rows = db.exec(select(ProjectHistory).order_by(ProjectHistory.id.desc()).limit(max(1, min(limit, 200)))).all()
        return {"history": [{"id": r.id, "name": r.name, "template": r.template, "path": r.path,
                             "created_at": r.created_at.isoformat(timespec="seconds"),
                             "exists": Path(r.path).exists()} for r in rows]}


@app.delete("/api/history")
async def clear_history():
    create_db_and_tables()
    with Session(engine) as db:
        for row in db.exec(select(ProjectHistory)).all():
            db.delete(row)
        db.commit()
    return {"success": True, "message": "History cleared (the projects themselves are untouched)."}


@app.post('/preview_pattern')
def preview_pattern(data: dict):
    pattern = data.get('pattern', '')
    try:
        expanded_paths = brace_expand(pattern)
        tree_string = "\n".join(expanded_paths)
        return {"success": True, "tree": tree_string}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _pattern_repo_root(data: dict, base: Path, expanded: list):
    """Folder in which git / GitHub may be initialised for a pattern, or None when neither is requested.

    A pattern has no 'project folder' of its own, so the repository is only created when the whole
    pattern lives in ONE top-level folder that does not exist yet: that way nothing that was
    already in the chosen folder can be committed (or pushed) by accident.
    """
    if not (data.get("git") or data.get("github")):
        return None
    tops = set()
    for relative in expanded:
        parts = Path(relative).parts
        if not parts or Path(relative).is_absolute() or ".." in parts:
            raise RequestError("Git and GitHub need a pattern inside one new folder, e.g. my-app/{src/,docs/}.")
        tops.add(parts[0])
        if len(parts) == 1 and is_file_path(relative):
            raise RequestError("Git and GitHub need a folder: start the pattern with one, e.g. my-app/{src/,docs/}.")
    if len(tops) != 1:
        raise RequestError("Git and GitHub need ONE top-level folder (e.g. my-app/{src/,docs/}); "
                           f"this pattern creates {len(tops)}.")
    root = base / next(iter(tops))
    if root.exists():
        raise RequestError(f"'{root.name}' already exists in {base}: git and GitHub only work on a new folder, "
                           "so that nothing already there is committed. Choose another name.")
    return root


@app.post('/create_pattern')
def create_pattern_web(data: dict):
    """Create the folders and files of a pattern. Nothing that already exists is touched:
    existing folders are kept and existing files are left as they are (reported as skipped)."""
    pattern = (data.get('pattern') or '').strip()
    try:
        if not pattern:
            raise RequestError("Enter a pattern.")
        base = Path(_base_path(data))
        created, skipped = [], []
        expanded = brace_expand(pattern)
        repo_root = _pattern_repo_root(data, base, expanded)
        for relative in expanded:
            target = base / relative
            if not is_path_safe(str(target)):
                raise RequestError(f"Unsafe path: {target}")
            if is_file_path(relative):
                if target.exists():
                    skipped.append(relative)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
            else:
                if target.exists():
                    skipped.append(relative)
                    continue
                target.mkdir(parents=True, exist_ok=True)
            created.append(relative)
    except RequestError as e:
        return {"message": str(e), "success": False}
    except Exception as e:
        return {"message": f"Error creating project: {e}", "success": False}
    _remember(str(base), pattern, "pattern", str(base))
    message = f"Created {len(created)} item(s) in {base}."
    if skipped:
        message += f" Left {len(skipped)} existing item(s) untouched."
    extra = _publish(data, str(repo_root), repo_root.name) if repo_root else {}
    return {"message": message, "success": True, "created": created, "skipped": skipped, **extra}


@app.post('/create_template')
def create_template_web(data: dict):
    template_type = data.get('template_type', '')
    if not template_type:
        return {"message": "Choose a template.", "success": False}
    return _create_project(data, template_type)


@app.post('/preview_docker_compose')
def preview_docker_compose(data: dict):
    components = data.get('components', [])
    try:
        name = (data.get('project_name') or '').strip() or 'my-project'
        template = DockerComposeFactory.create(components, name, _port_config(data))
        return {"success": True, "compose_yml": template.get('docker-compose.yml', '# No docker-compose.yml generated')}
    except RequestError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post('/create_docker')
def create_docker_web(data: dict):
    components = data.get('components', [])
    if not components:
        return {"message": "Select at least one component.", "success": False}
    try:
        ports = _port_config(data)
    except RequestError as e:
        return {"message": str(e), "success": False}
    return _create_project(data, 'docker', components, ports)

# --- Static Files ---
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="spa")
