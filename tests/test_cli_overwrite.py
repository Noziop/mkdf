"""The CLI pattern / simple-path modes must never destroy what already exists (unless --force)."""
import sys

import pytest

from mkdf import main as mkdf_main
from mkdf.core import create_from_pattern, create_simple_path
from mkdf.fs.dir_creator import create_directory
from mkdf.fs.file_creator import create_file


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def _run(*args):
        monkeypatch.setattr(sys, "argv", ["mkdf", *args])
        with pytest.raises(SystemExit) as exit_info:
            mkdf_main.main()
        return exit_info.value.code, capsys.readouterr().out

    return _run


@pytest.fixture
def precious(tmp_path):
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "data.txt").write_text("precious")
    (tmp_path / "note.txt").write_text("hello")
    return tmp_path


def test_existing_directory_is_not_deleted(run, precious):
    # regression: `mkdf keep/` removed the folder and everything in it
    code, out = run("keep/")
    assert code == 0 and "already exists" in out
    assert (precious / "keep" / "data.txt").read_text() == "precious"


def test_existing_file_is_not_truncated(run, precious):
    # regression: `mkdf note.txt` emptied the file
    code, out = run("note.txt")
    assert code == 0 and "already exists" in out
    assert (precious / "note.txt").read_text() == "hello"


def test_new_paths_are_created_next_to_existing_ones(run, precious):
    code, out = run("keep/", "fresh.txt", "newdir/")
    assert code == 0
    assert (precious / "fresh.txt").is_file() and (precious / "newdir").is_dir()
    assert (precious / "keep" / "data.txt").read_text() == "precious"


def test_pattern_skips_what_exists_and_creates_the_rest(run, precious):
    code, out = run("{keep/data.txt,note.txt,keep/sub/,extra.py}")
    assert code == 0 and out.count("[SKIP]") == 2
    assert (precious / "keep" / "data.txt").read_text() == "precious"
    assert (precious / "note.txt").read_text() == "hello"
    assert (precious / "keep" / "sub").is_dir() and (precious / "extra.py").is_file()


def test_pattern_run_twice_is_harmless(run, tmp_path):
    assert run("proj/{src/,docs/readme.md}")[0] == 0
    (tmp_path / "proj" / "docs" / "readme.md").write_text("mine")
    code, out = run("proj/{src/,docs/readme.md}")
    assert code == 0 and "Nothing to do" in out
    assert (tmp_path / "proj" / "docs" / "readme.md").read_text() == "mine"


def test_force_replaces_what_exists(run, precious):
    code, _ = run("--force", "note.txt", "keep/")
    assert code == 0
    assert (precious / "note.txt").read_text() == ""
    assert list((precious / "keep").iterdir()) == []


def test_short_force_flag_too(run, precious):
    run("-f", "note.txt")
    assert (precious / "note.txt").read_text() == ""


def test_real_errors_exit_with_a_failure_code(run, tmp_path):
    code, out = run("/etc/mkdf-should-never-exist.txt")
    assert code == 1 and "[ERROR]" in out
    assert not (tmp_path / "etc").exists()


def test_library_defaults_are_safe(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").write_text("x")
    (tmp_path / "f.txt").write_text("y")
    with pytest.raises(FileExistsError):
        create_directory(tmp_path / "d")
    with pytest.raises(FileExistsError):
        create_file(tmp_path / "f.txt")
    assert (tmp_path / "d" / "f").read_text() == "x" and (tmp_path / "f.txt").read_text() == "y"
    create_file(tmp_path / "f.txt", overwrite=True)
    assert (tmp_path / "f.txt").read_text() == ""


def test_create_simple_path_and_pattern_report_what_they_did(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert create_simple_path("a.txt") is True
    assert create_simple_path("a.txt") is False
    created, skipped = create_from_pattern("p/{a/,b.txt}")
    assert created == ["p/a/", "p/b.txt"] and skipped == []
    created, skipped = create_from_pattern("p/{a/,c.txt}")
    assert created == ["p/c.txt"] and skipped == ["p/a/"]


def test_a_successful_pattern_shows_no_error_panel(run, tmp_path):
    # regression: progress.update() raised TypeError after creating the files, printing a red "Error" panel
    code, out = run("proj/{src/,docs/readme.md}")
    assert code == 0 and "Error" not in out and "Failed" not in out
    assert (tmp_path / "proj" / "docs" / "readme.md").is_file()
