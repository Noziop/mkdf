"""Stale web PID file, path-safety check, well-known extensionless files."""
import os
import subprocess
import sys

import pytest
from typer.testing import CliRunner

import mkdf.main  # noqa: F401  (registers `web`)
from mkdf.cli.commands import web as web_cmd
from mkdf.cli.parsers.main_parser import app
from mkdf.fs.fs_utils import is_path_safe
from mkdf.fs.path_analyzer import is_file_path

runner = CliRunner()


# ---- web PID file pointing at somebody else's process ----

@pytest.fixture
def pidfile(tmp_path, monkeypatch):
    f = tmp_path / "web.pid"
    monkeypatch.setattr(web_cmd, "PID_FILE", f)
    return f


def test_stop_never_signals_a_process_that_is_not_mkdf(pidfile, monkeypatch):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        pidfile.write_text(f"{other.pid} 9500\n")
        signalled = []
        with monkeypatch.context() as m:  # os is a shared module: undo before the cleanup below kills `other`
            m.setattr(web_cmd.os, "kill", lambda *a: signalled.append(a))
            result = runner.invoke(app, ["web", "stop"])
        assert signalled == []
        assert result.exit_code == 0
        assert "not running" in result.output
        assert not pidfile.exists()
        assert other.poll() is None  # still alive
    finally:
        other.kill()
        other.wait()


def test_status_and_start_ignore_a_stale_pid_belonging_to_another_program(pidfile):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        pidfile.write_text(f"{other.pid} 9500\n")
        assert web_cmd.is_server_running() is False
        assert not pidfile.exists()
        pidfile.write_text(f"{other.pid} 9500\n")
        assert "not running" in runner.invoke(app, ["web", "status"]).output
    finally:
        other.kill()
        other.wait()


def test_a_dead_pid_is_not_a_server(pidfile):
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    pidfile.write_text(f"{p.pid} 9500\n")
    assert web_cmd.is_server_running() is False


def test_recognises_a_real_mkdf_server_command_line(pidfile):
    server = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "mkdf.web.server:app"])
    try:
        assert web_cmd._is_mkdf_server(server.pid) is True
    finally:
        server.kill()
        server.wait()


# ---- is_path_safe ----

@pytest.mark.parametrize("path", ["/etc/x", "/etc", "/usr/local/bin", "/var/lib/x", "/bin/sh", "/lib64/x", "/tmp/../etc/x", "/"])
def test_system_paths_are_unsafe(path):
    assert is_path_safe(path) is False


@pytest.mark.parametrize("path", ["/library", "/binary", "/variant/x", "/etcetera/x", "/opt/x", "/mnt/data/x"])
def test_prefix_lookalikes_are_safe(path):
    assert is_path_safe(path) is True


def test_a_symlink_to_a_system_folder_is_unsafe(tmp_path):
    link = tmp_path / "innocent"
    link.symlink_to("/etc")
    assert is_path_safe(str(link / "x")) is False
    assert is_path_safe(str(link)) is False


# ---- well-known files without extension ----

@pytest.mark.parametrize("path", ["Makefile", "proj/Makefile", "proj/Dockerfile", "LICENSE", "a/b/license", "README", "x/Procfile", "CODEOWNERS"])
def test_well_known_files_are_files(path):
    assert is_file_path(path) is True


@pytest.mark.parametrize("path", ["Makefile/", "src", "docs/", "license-notes", "Makefiles"])
def test_look_alikes_and_trailing_slash_stay_directories(path):
    assert is_file_path(path) is False


def test_cli_creates_files_not_folders(tmp_path):
    r = subprocess.run([sys.executable, "-m", "mkdf.main", "noext/{LICENSE,Makefile,Dockerfile,.gitignore,src/}"],
                       cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    for name in ("LICENSE", "Makefile", "Dockerfile", ".gitignore"):
        assert (tmp_path / "noext" / name).is_file(), name
    assert (tmp_path / "noext" / "src").is_dir()


def test_bare_known_filename_creates_a_file(tmp_path):
    r = subprocess.run([sys.executable, "-m", "mkdf.main", "Makefile"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "Makefile").is_file()


def test_cli_survives_an_ascii_only_output_encoding(tmp_path):
    """Regression (found by the Windows CI): emoji in the success panel crashed on a cp1252/ascii stream."""
    import subprocess
    import sys
    env = {**os.environ, "PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0", "HOME": str(tmp_path)}
    result = subprocess.run([sys.executable, "-m", "mkdf.main", str(tmp_path / "p" / "a.txt")],
                            capture_output=True, text=True, env=env, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "UnicodeEncodeError" not in result.stderr
    assert (tmp_path / "p" / "a.txt").exists()
