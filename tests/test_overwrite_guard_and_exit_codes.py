"""--force must never delete the folder you are in (or home, or /); failed creations must exit non-zero.

Every test runs inside tmp_path with HOME pointed at it. Tests that probe dangerous targets
(cwd, parents, home, '/') replace shutil.rmtree by a function that fails the test, so a
regression of the guard can never delete anything for real.
"""
import subprocess
import sys

import pytest
from typer.testing import CliRunner

from mkdf.cli.parsers.main_parser import app
from mkdf.fs import dir_creator
from mkdf.fs.dir_creator import create_directory
from mkdf.fs.fs_utils import UnsafeOverwriteError, check_replaceable, protected_reason

runner = CliRunner()


@pytest.fixture
def work(tmp_path, monkeypatch):
    w = tmp_path / "work"
    (w / "sub" / "inner").mkdir(parents=True)
    (w / "sub" / "inner" / "data.txt").write_text("precious")
    (w / "top.txt").write_text("top")
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(w)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    return w


@pytest.fixture
def no_rmtree(monkeypatch):
    def boom(path, *a, **k):
        pytest.fail(f"shutil.rmtree({path!r}) was called: the guard did not stop it")
    monkeypatch.setattr(dir_creator.shutil, "rmtree", boom)


def intact(w):
    return (w / "top.txt").read_text() == "top" and (w / "sub" / "inner" / "data.txt").read_text() == "precious"


@pytest.mark.parametrize("target", [".", "./", "", ".."])
def test_force_never_empties_the_current_folder_or_its_parent(work, no_rmtree, target):
    result = runner.invoke(app, ["create", target, "fastapi", "--force"])
    assert result.exit_code == 1, result.output
    assert "Refusing to replace" in result.output
    assert intact(work)


def test_force_docker_on_current_folder_is_refused(work, no_rmtree):
    result = runner.invoke(app, ["create", ".", "docker", "fastapi", "--force"])
    assert result.exit_code == 1
    assert intact(work)


def test_library_refuses_cwd_parents_home_root_and_symlinks(work, no_rmtree, tmp_path):
    link = tmp_path / "link"
    link.symlink_to(work)
    for p in (work, work.parent, tmp_path / "home", "/", link, work / "sub" / ".."):
        assert protected_reason(p), p
        with pytest.raises(UnsafeOverwriteError):
            check_replaceable(p)
        with pytest.raises(ValueError):  # UnsafeOverwriteError, or the path-safety check for '/'
            create_directory(p, overwrite=True)
    assert intact(work)


def test_a_normal_subfolder_can_still_be_replaced(work):
    assert protected_reason(work / "sub") is None
    create_directory(work / "sub", overwrite=True)
    assert (work / "sub").is_dir() and not (work / "sub" / "inner").exists()
    assert runner.invoke(app, ["create", "app", "fastapi"]).exit_code == 0
    (work / "app" / "marker").write_text("x")
    result = runner.invoke(app, ["create", "app", "fastapi", "--force"])
    assert result.exit_code == 0, result.output
    assert not (work / "app" / "marker").exists()


def test_plain_path_force_on_current_folder_is_an_error(work):
    r = subprocess.run([sys.executable, "-m", "mkdf.main", "./", "--force"], cwd=work, capture_output=True, text=True)
    assert r.returncode == 1, r.stdout + r.stderr
    assert intact(work)


@pytest.mark.parametrize("args", [["create", "x", "nosuch"], ["create", "x", "docker", "nosuchcomp"]])
def test_unknown_template_or_component_exits_1(work, args):
    result = runner.invoke(app, args)
    assert result.exit_code == 1, result.output
    assert "Error" in result.output
    assert "created successfully" not in result.output


def test_unexpected_failure_exits_1(work, monkeypatch):
    from mkdf import core

    def deny(*a, **k):
        raise PermissionError("denied")

    monkeypatch.setattr(core, "create_directory", deny)
    result = runner.invoke(app, ["create", "x", "fastapi"])
    assert result.exit_code == 1
    assert "created successfully" not in result.output
