"""`mkdf web start/status/stop` really start, report and stop the complete interface."""
import os
import signal
import time
import urllib.request

import pytest
from typer.testing import CliRunner

import mkdf.main  # noqa: F401  (registers the `web` sub-command on the app)
from mkdf.cli.commands import web as web_cmd
from mkdf.cli.parsers.main_parser import app

runner = CliRunner()


@pytest.fixture
def isolated_web(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))  # inherited by the detached server
    monkeypatch.setattr(web_cmd, "PID_FILE", home / ".config" / "mkdf" / "web.pid")
    yield
    state = web_cmd._read_state()
    if state and web_cmd.psutil.pid_exists(state[0]):  # only the server this test started
        os.kill(state[0], signal.SIGTERM)


def test_status_when_nothing_runs(isolated_web):
    result = runner.invoke(app, ["web", "status"])
    assert result.exit_code == 0
    assert "not running" in result.output


def test_bare_web_command_starts_the_server(isolated_web, monkeypatch):
    # regression: `mkdf web` alone printed "Missing command" although the help said it launches the interface
    seen = {}
    monkeypatch.setattr(web_cmd, "start_web_server", lambda port=None, detach=True: seen.update(port=port, detach=detach))
    result = runner.invoke(app, ["web", "--port", "9611", "--no-detach"])
    assert result.exit_code == 0, result.output
    assert seen == {"port": 9611, "detach": False}
    assert "Missing command" not in result.output


def test_web_subcommands_still_work_after_the_default(isolated_web, monkeypatch):
    monkeypatch.setattr(web_cmd, "start_web_server", lambda **k: pytest.fail("a subcommand must not start the server"))
    result = runner.invoke(app, ["web", "status"])
    assert result.exit_code == 0 and "not running" in result.output


def test_start_status_stop_cycle(isolated_web):
    from mkdf.utils import find_free_port

    port = find_free_port(19500)
    started = runner.invoke(app, ["web", "start", "--port", str(port)])
    assert started.exit_code == 0, started.output
    assert f"http://localhost:{port}" in started.output

    status = runner.invoke(app, ["web", "status"])
    assert "is running" in status.output and str(port) in status.output

    body = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/themes", timeout=5).read()
    assert b"artistic" in body
    assert urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).status == 200  # the UI itself

    stopped = runner.invoke(app, ["web", "stop"])
    assert "stopped" in stopped.output

    deadline = time.time() + 5
    while time.time() < deadline and runner.invoke(app, ["web", "status"]).output.find("not running") < 0:
        time.sleep(0.2)
    assert "not running" in runner.invoke(app, ["web", "status"]).output
