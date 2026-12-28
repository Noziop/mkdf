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
