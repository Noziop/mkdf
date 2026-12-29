"""Bad input must be refused with a clear message and a non-zero exit code, not turned into a broken project."""
import subprocess
import sys

import pytest
from typer.testing import CliRunner

from mkdf.cli.parsers.main_parser import app
from mkdf.fs.brace_expansion import brace_expand

runner = CliRunner()


@pytest.fixture(autouse=True)
def _in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


def test_docker_without_component_is_refused(tmp_path):
    result = runner.invoke(app, ["create", "empty", "docker"])
    assert result.exit_code == 1, result.output
    assert "at least one component" in result.output.replace("\n", " ")
    assert not (tmp_path / "empty" / "docker-compose.yml").exists()


@pytest.mark.parametrize("opt", ["--backend-port", "--frontend-port", "--db-port", "--redis-port", "--prometheus-port",
                                 "--grafana-port", "--traefik-port", "--traefik-https-port", "--traefik-dashboard-port"])
@pytest.mark.parametrize("value", ["0", "-5", "80", "1023", "65536", "99999", "abc"])
def test_port_options_reject_out_of_range_values(tmp_path, opt, value):
    result = runner.invoke(app, ["create", "p", "docker", "fastapi", opt, value])
    assert result.exit_code == 2, result.output
    assert not (tmp_path / "p").exists()


@pytest.mark.parametrize("value", ["1024", "8080", "65535"])
def test_port_options_accept_valid_values(tmp_path, value):
    result = runner.invoke(app, ["create", "ok", "docker", "fastapi", "--backend-port", value])
    assert result.exit_code == 0, result.output
    assert f"{value}:8000" in (tmp_path / "ok" / "docker-compose.yml").read_text()


@pytest.mark.parametrize("value", ["garbage", "172.20.0.0", "172.20.0.5/16", "300.1.1.0/24", "fd00::/64", "172.20.0.0/99"])
def test_subnet_must_be_a_valid_ipv4_network(tmp_path, value):
    result = runner.invoke(app, ["create", "s", "docker", "fastapi", "--subnet", value])
    assert result.exit_code == 2, result.output
    assert not (tmp_path / "s").exists()


def test_valid_subnet_is_used(tmp_path):
    result = runner.invoke(app, ["create", "s", "docker", "fastapi", "--subnet", "10.77.0.0/24"])
    assert result.exit_code == 0, result.output
    assert "10.77.0.0/24" in (tmp_path / "s" / "docker-compose.yml").read_text()


@pytest.mark.parametrize("pattern", ["a/{b,c", "a/b,c}", "a/{b,{c,d}", "x{", "}"])
def test_unbalanced_braces_are_an_error(tmp_path, pattern):
    with pytest.raises(ValueError, match="Unbalanced braces"):
        brace_expand(pattern)
    r = subprocess.run([sys.executable, "-m", "mkdf.main", pattern], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "created successfully" not in r.stdout
    assert [p.name for p in tmp_path.iterdir() if p.name != "home"] == []


def test_balanced_patterns_still_work():
    assert brace_expand("p/{a,b}/{1..2}.txt") == ["p/a/1.txt", "p/a/2.txt", "p/b/1.txt", "p/b/2.txt"]
    assert brace_expand("test/{}") == ["test/"]


@pytest.mark.parametrize("value", ["99999", "0", "80", "abc"])
def test_web_port_is_validated(value):
    from mkdf.cli.commands.web import web
    result = runner.invoke(web, ["start", "--port", value])
    assert result.exit_code == 2, result.output
    result = runner.invoke(web, ["--port", value])
    assert result.exit_code == 2, result.output
