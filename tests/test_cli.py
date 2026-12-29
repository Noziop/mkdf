"""End-to-end tests of the CLI through Typer's runner (real file creation in tmp dirs)."""
import os

import pytest
import yaml
from typer.testing import CliRunner

from mkdf.cli.parsers.main_parser import app

runner = CliRunner()


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_help_examples_are_one_per_line_and_point_to_a_real_command():
    result = runner.invoke(app, ["--help"], env={"COLUMNS": "100"})
    lines = [l.strip() for l in result.output.splitlines()]
    assert any(l.startswith("mkdf web") and "web interface" in l for l in lines)
    assert any(l.startswith("mkdf create myapp fastapi") for l in lines)  # not glued to another example


def test_help_lists_commands():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "create" in result.output and "web" in result.output


def test_create_docker_combo(workdir):
    result = runner.invoke(
        app,
        ["create", "demo-app", "docker", "fastapi", "react", "postgresql",
         "--backend-port", "8010", "--frontend-port", "3010", "--db-port", "5440"],
    )
    assert result.exit_code == 0, result.output
    project = workdir / "demo-app"
    assert (project / "backend").is_dir() and (project / "frontend").is_dir()
    compose = yaml.safe_load((project / "docker-compose.yml").read_text())
    assert set(compose["services"]) == {"fastapi", "react", "postgresql"}
    assert "8010:8000" in compose["services"]["fastapi"]["ports"][0] or "8010" in str(compose["services"]["fastapi"]["ports"])
    # frontend wired to the published backend port
    assert "localhost:8010/api" in (project / "frontend/src/App.js").read_text()
    assert "docker compose up -d" in result.output


def test_create_simple_template(workdir):
    result = runner.invoke(app, ["create", "plain", "simple"])
    assert result.exit_code == 0, result.output
    assert (workdir / "plain").is_dir()
    assert any((workdir / "plain").rglob("*")), "template produced no files"


def test_create_unknown_template_fails_cleanly(workdir):
    result = runner.invoke(app, ["create", "nope", "no-such-template"])
    assert not (workdir / "nope" / "docker-compose.yml").exists()
    assert not isinstance(result.exception, (AttributeError, KeyError, TypeError)), result.exception


def test_brace_pattern_creates_structure(workdir):
    from mkdf.core import create_from_pattern

    create_from_pattern("proj/{src/,docs/readme.md}")
    assert (workdir / "proj/src").is_dir()
    assert (workdir / "proj/docs/readme.md").is_file()
