"""Small CLI defects from the audit: success-panel location, --verbose, config handling, menu feedback."""
import json
import subprocess
import sys

import pytest


def out(r):
    return r.stdout + r.stderr  # log lines go to stderr


def run(args, cwd, home, **env):
    import os
    e = {**os.environ, "HOME": str(home), "TERM": "dumb", "COLUMNS": "200", **env}
    return subprocess.run([sys.executable, "-m", "mkdf.main", *args], cwd=cwd, capture_output=True, text=True, env=e)


@pytest.fixture
def box(tmp_path):
    (tmp_path / "home").mkdir()
    (tmp_path / "work").mkdir()
    return tmp_path / "work", tmp_path / "home"


# ---- location shown after a pattern ----

@pytest.mark.parametrize("pattern,expected", [
    ("my-app/{src/a,docs/R.md}", "work/my-app"),
    ("{x,y}/{p,q}/f.txt", "work"),
    ("solo.txt", "work"),
    ("../outside_{a,b}", "."),  # the parent of work
])
def test_success_panel_shows_the_real_location(box, pattern, expected):
    work, home = box
    r = run([pattern], work, home)
    assert r.returncode == 0, r.stdout + r.stderr
    line = next(l for l in r.stdout.splitlines() if "Location:" in l)
    shown = line.split("Location:")[1].strip().rstrip("│").strip()
    want = work.parent if expected == "." else work.parent / expected
    assert shown == str(want), (shown, want)
    assert "{" not in shown


# ---- --verbose and the configurable log level ----

def test_verbose_shows_details_and_default_is_quiet(box):
    work, home = box
    assert "Found free port" not in out(run(["create", "q", "docker", "fastapi"], work, home))
    assert "Found free port" in out(run(["create", "v", "docker", "fastapi", "--verbose"], work, home))


def test_console_log_level_from_config_and_env_priority(box):
    work, home = box
    (home / ".config" / "mkdf").mkdir(parents=True)
    (home / ".config" / "mkdf" / "config.json").write_text(json.dumps({"console_log_level": "INFO"}))
    assert "Found free port" in out(run(["create", "a", "docker", "fastapi"], work, home))
    assert "Found free port" not in out(run(["create", "b", "docker", "fastapi"], work, home, MKDF_LOG_LEVEL="WARNING"))


# ---- configuration file ----

@pytest.fixture
def cfg(tmp_path, monkeypatch):
    from mkdf.config import config_manager as cm
    d = tmp_path / "cfg"
    d.mkdir()
    monkeypatch.setattr(cm, "CONFIG_DIR", d)
    monkeypatch.setattr(cm, "CONFIG_FILE", d / "config.json")
    return cm, d / "config.json"


def test_corrupt_config_is_kept_aside_not_overwritten(cfg, capsys):
    cm, f = cfg
    f.write_text("{bad json")
    mgr = cm.ConfigManager()
    assert mgr.get("web_port_start") == 9500
    assert (f.parent / "config.json.bad").read_text() == "{bad json"
    assert "not a valid configuration" in capsys.readouterr().err
    mgr.set("author_name", "Me")
    assert (f.parent / "config.json.bad").read_text() == "{bad json"
    assert json.loads(f.read_text()) == {"author_name": "Me"}


@pytest.mark.parametrize("content", ["[]", '"text"', "42"])
def test_config_that_is_not_an_object_is_handled(cfg, content):
    cm, f = cfg
    f.write_text(content)
    assert cm.ConfigManager().get("web_port_start") == 9500
    assert (f.parent / "config.json.bad").exists()


def test_saving_writes_only_what_differs_from_the_defaults(cfg):
    cm, f = cfg
    mgr = cm.ConfigManager()
    mgr.set("web_port_start", 9700)
    assert json.loads(f.read_text()) == {"web_port_start": 9700}
    mgr.set("web_port_start", 9500)  # back to the default: nothing to remember
    assert json.loads(f.read_text()) == {}


# ---- menu feedback ----

def test_main_menu_says_when_the_choice_is_invalid(monkeypatch, capsys):
    from mkdf.cli.interfaces import interactive_mode as im

    answers = iter(["99", "0"])
    monkeypatch.setattr("builtins.input", lambda *a: next(answers))
    monkeypatch.setattr(im, "show_main_menu", lambda: None)
    monkeypatch.setattr(im.os, "system", lambda c: 0)
    monkeypatch.setattr(im.time, "sleep", lambda s: None)
    im.start_interactive_mode()
    assert "Invalid choice: '99'" in capsys.readouterr().out
