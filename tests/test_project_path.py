"""get_project_path: where the guided mode / menu create projects."""
import os

import pytest

from mkdf.cli.validators.path import get_project_path


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def ask(monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda _="": answer)


def test_dot_means_current_folder(tmp_path, home, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    ask(monkeypatch, ".")
    assert get_project_path() == str(work)
    assert not (home / "projects" / "work").exists()


def test_relative_path_is_relative_to_current_folder(tmp_path, home, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    ask(monkeypatch, "demo/sub")
    assert get_project_path() == str(work / "demo" / "sub")


def test_parent_path(tmp_path, home, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    ask(monkeypatch, "..")
    assert get_project_path() == str(tmp_path)


def test_absolute_and_tilde_paths_unchanged(tmp_path, home, monkeypatch):
    ask(monkeypatch, str(tmp_path / "abs"))
    assert get_project_path() == str(tmp_path / "abs")
    ask(monkeypatch, "~/x")
    assert get_project_path() == str(home / "x")


def test_empty_answer_uses_default_folder(home, monkeypatch):
    ask(monkeypatch, "")
    assert get_project_path() == str(home / "projects")
