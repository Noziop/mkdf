"""Tests of the FastAPI web backend (no browser, no database access)."""
import importlib
import sys

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    # server.py touches ~/.config/mkdf at import time: keep it away from the real home
    mp = pytest.MonkeyPatch()
    mp.setenv("HOME", str(tmp_path_factory.mktemp("home")))
    sys.modules.pop("mkdf.web.server", None)
    module = importlib.import_module("mkdf.web.server")
    yield module
    mp.undo()


@pytest.fixture
def client(server, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return TestClient(server.app)  # no `with`: startup (DB creation) is not triggered


def test_themes(client):
    data = client.get("/api/themes").json()
    assert "dark" in data["artistic"]


def test_templates_exclude_docker(client):
    data = client.get("/api/templates").json()
    assert data and "docker" not in data


def test_preview_pattern(client):
    data = client.post("/preview_pattern", json={"pattern": "app/{src/,docs/readme.md}"}).json()
    assert data["success"] is True
    assert "app/docs/readme.md" in data["tree"]


def test_create_pattern(client, tmp_path):
    data = client.post("/create_pattern", json={"pattern": "web-proj/{a/,b/c.txt}"}).json()
    assert data["success"] is True
    assert (tmp_path / "web-proj/a").is_dir()
    assert (tmp_path / "web-proj/b/c.txt").is_file()


def test_preview_docker_compose_is_valid_yaml(client):
    import yaml

    data = client.post("/preview_docker_compose", json={"components": ["fastapi", "react", "postgresql"]}).json()
    assert data["success"] is True
    assert set(yaml.safe_load(data["compose_yml"])["services"]) == {"fastapi", "react", "postgresql"}


def test_create_docker(client, tmp_path):
    data = client.post("/create_docker", json={"project_name": "dock", "components": ["express", "vue"]}).json()
    assert data["success"] is True, data
    assert (tmp_path / "dock/docker-compose.yml").is_file()


def test_create_template_unknown_reports_error(client):
    data = client.post("/create_template", json={"project_name": "x", "template_type": "no-such"}).json()
    assert data["success"] is False


def test_static_index_is_served(client):
    assert client.get("/").status_code == 200


def test_create_docker_unknown_component_reports_error(client, tmp_path):
    data = client.post("/create_docker", json={"project_name": "bad", "components": ["no-such-service"]}).json()
    assert data["success"] is False


def test_startup_creates_the_database_and_theme_is_persisted(server):
    """The lifespan handler creates the tables; setting a theme then works end to end."""
    with TestClient(server.app) as c:  # `with` runs the lifespan startup
        assert server.DB_PATH.exists()
        assert c.post("/api/config/theme", params={"theme": "cyberpunk"}).json() == {"message": "Theme set to cyberpunk"}
        with server.Session(server.engine) as db:
            assert db.exec(server.select(server.WebConfig)).first().theme == "cyberpunk"


# ----- web interface: options, safety, history, ports, GitHub ------------------------------------

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "src" / "mkdf" / "web" / "static"


def test_options_describe_what_the_forms_offer(client):
    data = client.get("/api/options").json()
    assert data["version"] and data["default_base_path"]
    assert "fastapi" in sum(data["templates"].values(), []) and "docker" not in data["templates"]
    components = sum(data["docker_components"].values(), [])
    assert len(components) == len(set(components)), "one checkbox per component (no duplicates across categories)"
    assert {"github"} <= set(data) and {"available", "authenticated"} <= set(data["github"])


def test_every_docker_component_offered_is_generatable(client):
    # regression: the page listed springboot, kafka, caddy... which made the preview fail
    for group in client.get("/api/options").json()["docker_components"].values():
        for component in group:
            data = client.post("/preview_docker_compose", json={"components": [component]}).json()
            assert data["success"] is True, (component, data)


def test_every_theme_has_a_stylesheet(client):
    for theme in client.get("/api/themes").json()["artistic"]:
        assert (STATIC / "css" / f"{theme}.css").is_file(), theme  # regression: 'girly' pointed to a missing file


def test_pattern_never_touches_what_exists(client, tmp_path):
    # regression: an existing folder was deleted and an existing file truncated
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "data.txt").write_text("precious")
    (tmp_path / "note.txt").write_text("hello")
    data = client.post("/create_pattern", json={"pattern": "{keep/,keep/data.txt,note.txt,new/f.py}"}).json()
    assert data["success"] is True
    assert (tmp_path / "keep" / "data.txt").read_text() == "precious"
    assert (tmp_path / "note.txt").read_text() == "hello"
    assert (tmp_path / "new" / "f.py").is_file()
    assert sorted(data["skipped"]) == ["keep/", "keep/data.txt", "note.txt"]


def test_existing_project_is_not_replaced_unless_asked(client, tmp_path):
    # regression: the web always called create_from_template(overwrite=True), deleting the folder
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj" / "mine.txt").write_text("x")
    refused = client.post("/create_template", json={"project_name": "proj", "template_type": "simple"}).json()
    assert refused["success"] is False and "already exists" in refused["message"]
    assert (tmp_path / "proj" / "mine.txt").exists()
    replaced = client.post("/create_template", json={"project_name": "proj", "template_type": "simple", "overwrite": True}).json()
    assert replaced["success"] is True and not (tmp_path / "proj" / "mine.txt").exists()


def test_base_path_is_honoured_and_validated(client, tmp_path):
    target = tmp_path / "elsewhere"
    target.mkdir()
    ok = client.post("/create_template", json={"project_name": "p", "template_type": "simple", "base_path": str(target)}).json()
    assert ok["success"] is True and (target / "p").is_dir()
    missing = client.post("/create_template", json={"project_name": "q", "template_type": "simple", "base_path": str(tmp_path / "nope")}).json()
    assert missing["success"] is False and "not an existing directory" in missing["message"]
    system = client.post("/create_template", json={"project_name": "q", "template_type": "simple", "base_path": "/etc"}).json()
    assert system["success"] is False


@pytest.mark.parametrize("name", ["", "  ", "a/b", "..", "."])
def test_bad_project_names_are_rejected(client, name):
    data = client.post("/create_template", json={"project_name": name, "template_type": "simple"}).json()
    assert data["success"] is False


def test_docker_ports_reach_the_compose_file(client, tmp_path):
    data = client.post("/create_docker", json={"project_name": "pp", "components": ["fastapi", "vue"],
                                               "ports": {"backend": 18900, "frontend": "18901"}}).json()
    assert data["success"] is True, data
    compose = (tmp_path / "pp" / "docker-compose.yml").read_text()
    assert "18900:8000" in compose and "18901:3000" in compose
    preview = client.post("/preview_docker_compose", json={"components": ["fastapi"], "ports": {"backend": 18950}}).json()
    assert "18950:8000" in preview["compose_yml"]


@pytest.mark.parametrize("ports,expected", [({"backend": 80}, "between"), ({"backend": "abc"}, "number"),
                                            ({"nope": 3000}, "Unknown"), ({"backend": 3000, "frontend": 3000}, "same port")])
def test_bad_ports_are_rejected(client, ports, expected):
    data = client.post("/create_docker", json={"project_name": "bp", "components": ["fastapi"], "ports": ports}).json()
    assert data["success"] is False and expected in data["message"]


def test_history_records_creations_and_can_be_cleared(server, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with TestClient(server.app) as c:
        c.delete("/api/history")
        c.post("/create_template", json={"project_name": "h1", "template_type": "simple"})
        c.post("/create_docker", json={"project_name": "h2", "components": ["fastapi", "postgresql"]})
        c.post("/create_pattern", json={"pattern": "x/y/"})
        c.post("/create_template", json={"project_name": "h1", "template_type": "simple"})  # refused: not recorded
        items = c.get("/api/history").json()["history"]
        assert [i["name"] for i in items] == ["x/y/", "h2", "h1"]
        assert items[1]["template"].startswith("docker: fastapi postgresql") and items[1]["exists"] is True
        assert c.delete("/api/history").json()["success"] is True
        assert c.get("/api/history").json()["history"] == []
        assert (tmp_path / "h1").is_dir()  # clearing the list never deletes a project


def test_github_step_after_creation_and_its_failure_keeps_the_project(client, tmp_path, monkeypatch, server):
    calls = []
    monkeypatch.setattr(server.gh, "publish_to_github", lambda path, name, public, org: calls.append((Path(path).name, name, public, org)))
    data = client.post("/create_template", json={"project_name": "g1", "template_type": "simple", "github": True,
                                                 "public": True, "org": " acme "}).json()
    assert data["success"] is True and data["github"]["success"] is True
    assert calls == [("g1", "g1", True, "acme")]

    def boom(*a):
        raise server.gh.GithubError("You are not logged in to GitHub. Run: gh auth login")
    monkeypatch.setattr(server.gh, "publish_to_github", boom)
    data = client.post("/create_template", json={"project_name": "g2", "template_type": "simple", "github": True}).json()
    assert data["success"] is True and data["github"]["success"] is False
    assert "gh auth login" in data["github"]["message"] and (tmp_path / "g2").is_dir()


def test_without_github_nothing_is_published(client, monkeypatch, server):
    monkeypatch.setattr(server.gh, "publish_to_github", lambda *a: pytest.fail("not requested"))
    assert client.post("/create_template", json={"project_name": "ng", "template_type": "simple"}).json()["success"] is True


# ----- the static page (no browser needed) -------------------------------------------------------

def test_page_loads_its_libraries_locally():
    html = (STATIC / "index.html").read_text()
    assert not re.search(r'(src|href)="https?://', html), "scripts and styles must be served locally (works offline)"
    for asset in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
        assert (STATIC / asset.removeprefix("/static/")).is_file(), asset


def test_every_tab_content_is_marked_active():
    # regression (the "empty shell"): every theme hides .tab-content unless it also has .active
    for theme in (STATIC / "css").glob("[a-z0-9]*.css"):
        if theme.name == "common.css":
            continue
        assert re.search(r"\.tab-content\s*\{\s*display:\s*none", theme.read_text()), theme.name
    for component in ("PatternCreator", "TemplateCreator", "DockerCreator", "HistorySection"):
        source = (STATIC / "js" / "components" / f"{component}.js").read_text()
        assert 'class="tab-content active"' in source, component


def test_app_registers_every_component_it_uses():
    app_js = (STATIC / "js" / "app.js").read_text()
    index = (STATIC / "index.html").read_text()
    for component in re.findall(r":\s*(\w+),?\s*$", app_js.split("components:")[1].split("},")[0], re.M):
        assert f"components/{component}.js" in index, component
