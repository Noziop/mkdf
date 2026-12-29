"""GitHub integration. `gh` is a fake script on PATH (nothing is ever created on GitHub); git is real."""
import os
import stat
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from mkdf import github as gh_mod
from mkdf.cli.parsers.main_parser import app

runner = CliRunner()

FAKE_GH = """#!/bin/sh
echo "$@" >> "$GH_LOG"
if [ "$1" = "auth" ] && [ "$FAKE_GH_LOGGED_OUT" = "1" ]; then exit 1; fi
if [ "$1" = "repo" ] && [ -n "$FAKE_GH_FAIL" ]; then echo "$FAKE_GH_FAIL" >&2; exit 1; fi
exit 0
"""


@pytest.fixture
def fake_gh(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "gh"
    script.write_text(FAKE_GH)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "gh.log"
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GH_LOG", str(log))
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
                 "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.chdir(tmp_path)
    return log


def calls(log: Path):
    return log.read_text().splitlines() if log.exists() else []


def git(path, *args):
    return subprocess.run(["git", *args], cwd=path, capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.parametrize("name,expected", [("my-app", "my-app"), ("Testage mkdf", "Testage-mkdf"), ("a/b c", "a-b-c"), ("..x..", "x")])
def test_repo_name(name, expected):
    assert gh_mod.repo_name(name) == expected


def test_repo_name_rejects_empty():
    with pytest.raises(gh_mod.GithubError):
        gh_mod.repo_name("---")


def test_create_with_github_is_private_by_default(fake_gh, tmp_path):
    result = runner.invoke(app, ["create", "shop", "docker", "fastapi", "react", "postgresql", "--github"])
    assert result.exit_code == 0, result.output
    project = tmp_path / "shop"
    assert git(project, "log", "--format=%s") == gh_mod.INITIAL_COMMIT_MESSAGE
    assert git(project, "branch", "--show-current") == "main"
    tracked = git(project, "ls-files").splitlines()
    assert "docker-compose.yml" in tracked and ".gitignore" in tracked and ".env.example" in tracked
    assert ".env" not in tracked  # local configuration is not committed
    last = calls(fake_gh)[-1]
    assert last.startswith("repo create shop --private --source . --remote origin --push")


def test_public_flag(fake_gh):
    result = runner.invoke(app, ["create", "open-one", "simple", "--github", "--public"])
    assert result.exit_code == 0, result.output
    assert "repo create open-one --public" in calls(fake_gh)[-1]


def test_org_creates_the_repository_under_the_organisation(fake_gh):
    result = runner.invoke(app, ["create", "team-app", "simple", "--org", "acme"])  # --org implies --github
    assert result.exit_code == 0, result.output
    assert "repo create acme/team-app --private" in calls(fake_gh)[-1]
    assert "acme organisation" in result.output


def test_org_with_public(fake_gh):
    result = runner.invoke(app, ["create", "team-app", "simple", "--github", "--org", "acme", "--public"])
    assert result.exit_code == 0, result.output
    assert "repo create acme/team-app --public" in calls(fake_gh)[-1]


@pytest.mark.parametrize("bad", ["acme/evil", "-acme", "acme-", "a--b", "x" * 40, "ac me"])
def test_invalid_org_is_rejected_before_git_init(fake_gh, tmp_path, bad):
    result = runner.invoke(app, ["create", "oops", "simple", "--org", bad])
    assert result.exit_code == 1
    assert "not a valid GitHub organisation" in " ".join(result.output.split())
    assert not (tmp_path / "oops" / ".git").exists()
    assert calls(fake_gh) == []


def test_guided_offer_passes_the_organisation(monkeypatch):
    from mkdf.cli.interfaces import guided_creation as g

    seen = {}
    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "gh_authenticated", lambda cwd=None: True)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda path, name, public, owner=None: seen.update(owner=owner) or True)
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: True)
    monkeypatch.setattr(g.typer, "prompt", lambda *a, **k: " acme ")
    g.offer_github("shop", "/x/shop")
    assert seen == {"owner": "acme"}


def test_without_flag_nothing_happens(fake_gh, tmp_path):
    result = runner.invoke(app, ["create", "plain", "simple"])
    assert result.exit_code == 0
    assert not (tmp_path / "plain" / ".git").exists()
    assert calls(fake_gh) == []


def test_not_logged_in_keeps_the_project_and_fails_clearly(fake_gh, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_GH_LOGGED_OUT", "1")
    result = runner.invoke(app, ["create", "solo", "simple", "--github"])
    assert result.exit_code == 1
    assert "gh auth login" in result.output
    assert (tmp_path / "solo").is_dir()
    assert not (tmp_path / "solo" / ".git").exists()  # prerequisites are checked before git init


def test_gh_missing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gh_mod.shutil, "which", lambda cmd: None if cmd == "gh" else "/usr/bin/" + cmd)
    result = runner.invoke(app, ["create", "nogh", "simple", "--github"])
    assert result.exit_code == 1
    assert "not installed" in result.output
    assert (tmp_path / "nogh").is_dir()


def test_gh_failure_is_reported(fake_gh, monkeypatch):
    monkeypatch.setenv("FAKE_GH_FAIL", "name already exists on this account")
    result = runner.invoke(app, ["create", "dup", "simple", "--github"])
    assert result.exit_code == 1
    assert "already exists" in result.output


def test_existing_git_repository_is_never_touched(fake_gh, tmp_path):
    project = tmp_path / "pre"
    project.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    with pytest.raises(gh_mod.GithubError, match="already a git repository"):
        gh_mod.publish_to_github(str(project), "pre")
    assert not any(c.startswith("repo create") for c in calls(fake_gh))


def test_existing_gitignore_is_kept(fake_gh, tmp_path):
    project = tmp_path / "keep"
    project.mkdir()
    (project / ".gitignore").write_text("custom\n")
    gh_mod.publish_to_github(str(project), "keep")
    assert (project / ".gitignore").read_text() == "custom\n"


def test_guided_offer_without_gh_prints_install_hint_and_never_asks_about_github(monkeypatch, capsys):
    from mkdf.cli.interfaces import guided_creation as g

    asked = []
    monkeypatch.setattr(gh_mod, "gh_available", lambda: False)
    monkeypatch.setattr(g.typer, "confirm", lambda q, **k: asked.append(q) or False)
    monkeypatch.setattr(gh_mod, "install_hint", lambda: "HINT-CMD")
    g.offer_github("p", "/tmp/p")
    assert "HINT-CMD" in capsys.readouterr().out
    assert not any("GitHub" in q for q in asked)


# ---- --git: local repository only (no gh, no GitHub) ----

def test_create_with_git_makes_a_local_repo_without_gh(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gh_mod, "gh_available", lambda: pytest.fail("--git must not need gh"))
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
                 "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}.items():
        monkeypatch.setenv(k, v)
    result = runner.invoke(app, ["create", "shop", "docker", "fastapi", "postgresql", "--git"])
    assert result.exit_code == 0, result.output
    project = tmp_path / "shop"
    assert git(project, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert git(project, "log", "--format=%s") == gh_mod.INITIAL_COMMIT_MESSAGE
    tracked = git(project, "ls-files").splitlines()
    assert "docker-compose.yml" in tracked and ".gitignore" in tracked
    assert ".env" not in tracked and ".env.example" in tracked


def test_git_on_an_existing_repo_fails_cleanly_and_keeps_history(tmp_path, monkeypatch):
    for k, v in {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com",
                 "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}.items():
        monkeypatch.setenv(k, v)
    (tmp_path / "mine.txt").write_text("x")
    gh_mod.init_repository(str(tmp_path))
    assert len(git(tmp_path, "log", "--format=%s").splitlines()) == 1
    with pytest.raises(gh_mod.GithubError, match="already a git repository"):
        gh_mod.init_repository(str(tmp_path))
    assert gh_mod.init_and_report(str(tmp_path)) is False
    assert len(git(tmp_path, "log", "--format=%s").splitlines()) == 1


def test_git_without_git_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(gh_mod.shutil, "which", lambda name: None)
    with pytest.raises(gh_mod.GithubError, match="git is not installed"):
        gh_mod.init_repository(str(tmp_path))


def test_github_flag_does_not_also_run_plain_git_init(tmp_path, fake_gh):
    result = runner.invoke(app, ["create", "shop", "docker", "fastapi", "--github", "--git"])
    assert result.exit_code == 0, result.output
    assert len(git(tmp_path / "shop", "log", "--format=%s").splitlines()) == 1
    assert any(c.startswith("repo create") for c in calls(fake_gh))


def test_guided_offers_local_git_when_gh_is_missing(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import guided_creation as g

    done = []
    monkeypatch.setattr(gh_mod, "gh_available", lambda: False)
    monkeypatch.setattr(gh_mod, "install_hint", lambda: "HINT")
    monkeypatch.setattr(gh_mod, "init_and_report", lambda path: done.append(path) or True)
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: True)
    g.offer_github("p", str(tmp_path))
    assert done == [str(tmp_path)]


def test_guided_offers_local_git_after_declining_github(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import guided_creation as g

    answers = iter([False, True])  # GitHub? no. Local git? yes.
    done = []
    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda *a, **k: pytest.fail("declined"))
    monkeypatch.setattr(gh_mod, "init_and_report", lambda path: done.append(path) or True)
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(answers))
    g.offer_github("p", str(tmp_path))
    assert done == [str(tmp_path)]


def test_guided_does_not_offer_git_when_github_was_chosen(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import guided_creation as g

    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "gh_authenticated", lambda cwd=None: True)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda *a, **k: True)
    monkeypatch.setattr(gh_mod, "init_and_report", lambda *a: pytest.fail("GitHub flow already inits the repo"))
    answers = iter([True, False])
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(answers))
    monkeypatch.setattr(g.typer, "prompt", lambda *a, **k: "")
    g.offer_github("p", str(tmp_path))


@pytest.mark.parametrize("answers,expected_public", [([True, False], False), ([True, True], True)])
def test_guided_offer_asks_then_publishes(monkeypatch, answers, expected_public):
    from mkdf.cli.interfaces import guided_creation as g

    seen = {}
    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "gh_authenticated", lambda cwd=None: True)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda path, name, public, owner=None: seen.update(path=path, name=name, public=public, owner=owner) or True)
    it = iter(answers)
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(it))
    monkeypatch.setattr(g.typer, "prompt", lambda *a, **k: "")
    g.offer_github("shop", "/x/shop")
    assert seen == {"path": "/x/shop", "name": "shop", "public": expected_public, "owner": None}


def test_guided_offer_declined(monkeypatch):
    from mkdf.cli.interfaces import guided_creation as g

    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda *a: pytest.fail("declined"))
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: False)
    g.offer_github("shop", "/x/shop")


def _logged_out(monkeypatch, login_ok):
    from mkdf.cli.interfaces import guided_creation as g

    state = {"in": False, "login_calls": 0, "published": []}
    monkeypatch.setattr(gh_mod, "gh_available", lambda: True)
    monkeypatch.setattr(gh_mod, "gh_authenticated", lambda cwd=None: state["in"])

    def login():
        state["login_calls"] += 1
        state["in"] = login_ok
        return login_ok

    monkeypatch.setattr(gh_mod, "gh_login", login)
    monkeypatch.setattr(gh_mod, "publish_and_report", lambda path, name, public, owner=None: state["published"].append((name, public, owner)) or True)
    return g, state


def test_guided_offer_logs_in_then_publishes(monkeypatch):
    g, state = _logged_out(monkeypatch, True)
    answers = iter([True, True, False])  # create? login now? public?
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(answers))
    monkeypatch.setattr(g.typer, "prompt", lambda *a, **k: "")
    g.offer_github("shop", "/x/shop")
    assert state["login_calls"] == 1 and state["published"] == [("shop", False, None)]


def test_guided_offer_login_declined(monkeypatch):
    g, state = _logged_out(monkeypatch, True)
    answers = iter([True, False])
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(answers))
    g.offer_github("shop", "/x/shop")
    assert state["login_calls"] == 0 and state["published"] == []


def test_guided_offer_login_failed(monkeypatch):
    g, state = _logged_out(monkeypatch, False)
    answers = iter([True, True])
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: next(answers))
    g.offer_github("shop", "/x/shop")
    assert state["login_calls"] == 1 and state["published"] == []


def test_login_not_asked_when_user_declines_repository(monkeypatch):
    g, state = _logged_out(monkeypatch, True)
    monkeypatch.setattr(g.typer, "confirm", lambda *a, **k: False)
    g.offer_github("shop", "/x/shop")
    assert state["login_calls"] == 0


@pytest.mark.parametrize("system,tools,expected", [
    ("Darwin", {"brew"}, "brew install gh"),
    ("Windows", {"winget"}, "winget install --id GitHub.cli"),
    ("Linux", {"dnf"}, "sudo dnf install gh"),
    ("Linux", {"pacman"}, "sudo pacman -S github-cli"),
    ("Linux", set(), "https://cli.github.com/"),
    ("FreeBSD", set(), "https://cli.github.com/"),
])
def test_install_hint(monkeypatch, system, tools, expected):
    monkeypatch.setattr(gh_mod.platform, "system", lambda: system)
    monkeypatch.setattr(gh_mod.shutil, "which", lambda t: "/bin/" + t if t in tools else None)
    assert expected in gh_mod.install_hint()


def test_gh_login_runs_interactive_login(fake_gh):
    assert gh_mod.gh_login() is True
    assert calls(fake_gh)[0].startswith("auth login")


def test_missing_gh_error_includes_install_hint(monkeypatch, tmp_path):
    monkeypatch.setattr(gh_mod, "gh_available", lambda: False)
    monkeypatch.setattr(gh_mod, "install_hint", lambda: "HINT-CMD")
    with pytest.raises(gh_mod.GithubError, match="HINT-CMD"):
        gh_mod.check_prerequisites(tmp_path)


def _run_menu(monkeypatch, tmp_path, fn, inputs, created):
    from mkdf.cli.interfaces import interactive_actions as ia

    seen = []
    monkeypatch.setattr(ia, "create_from_template", lambda *a, **k: created)
    monkeypatch.setattr(ia, "offer_github", lambda name, path: seen.append((name, path)))
    monkeypatch.setattr(ia, "get_project_path", lambda: str(tmp_path))
    monkeypatch.setattr(ia, "get_interactive_port_config", lambda: {})
    monkeypatch.setattr(ia, "show_templates_table", lambda: None)
    monkeypatch.setattr(ia, "show_docker_components_table", lambda: None)
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)
    monkeypatch.setattr(ia.os, "system", lambda c: 0)
    it = iter(inputs)
    monkeypatch.setattr("builtins.input", lambda *a: next(it))
    fn()
    return seen


def test_menu_docker_combo_offers_github(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import interactive_actions as ia

    seen = _run_menu(monkeypatch, tmp_path, ia.interactive_create_docker_combo, ["fastapi postgresql", "shop", "y"], True)
    assert seen == [("shop", str(tmp_path / "shop"))]


def test_menu_docker_combo_no_offer_when_creation_fails(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import interactive_actions as ia

    seen = _run_menu(monkeypatch, tmp_path, ia.interactive_create_docker_combo, ["fastapi postgresql", "shop", "y", "0"], False)
    assert seen == []


def test_menu_template_offers_github(monkeypatch, tmp_path):
    from mkdf.cli.interfaces import interactive_actions as ia

    seen = _run_menu(monkeypatch, tmp_path, ia.interactive_create_from_template, ["fastapi", "api", "y"], True)
    assert seen == [("api", str(tmp_path / "api"))]
