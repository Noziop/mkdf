"""The interactive settings menu must not crash (regression: NameError TEMPLATE_CATEGORIES)."""
import json

import pytest

from mkdf.cli.interfaces import interactive_actions as ia
from mkdf.config import config_manager as cm


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(cm, 'CONFIG_DIR', tmp_path)
    monkeypatch.setattr(cm, 'CONFIG_FILE', tmp_path / 'config.json')
    monkeypatch.setattr(ia, 'CONFIG_FILE', tmp_path / 'config.json')
    manager = cm.ConfigManager()
    monkeypatch.setattr(ia, 'config_manager', manager)
    monkeypatch.setattr(ia.os, 'system', lambda *_: 0)
    return manager


def answers(monkeypatch, *values):
    it = iter(values)
    monkeypatch.setattr('builtins.input', lambda *_: next(it))


def test_preferred_templates(isolated, monkeypatch, capsys):
    ia.show_templates_table  # noqa: B018 - must be importable
    answers(monkeypatch, 'fastapi', 'react', '')
    ia.set_preferred_templates()
    prefs = isolated.get('preferred_templates')
    assert prefs['backend'] == 'fastapi' and prefs['frontend'] == 'react'
    assert 'Invalid' not in capsys.readouterr().out


def test_preferred_templates_invalid_keeps_current(isolated, monkeypatch, capsys):
    answers(monkeypatch, 'nope', '', '')
    ia.set_preferred_templates()
    assert 'Invalid backend' in capsys.readouterr().out


def test_preferred_docker_combo(isolated, monkeypatch):
    answers(monkeypatch, 'fastapi postgresql')
    ia.set_preferred_docker_combo()
    assert isolated.get('preferred_docker_combo') == 'fastapi postgresql'


def test_simple_settings(isolated, monkeypatch, tmp_path):
    answers(monkeypatch, str(tmp_path / 'projects'))
    ia.set_default_project_path()
    assert (tmp_path / 'projects').is_dir()
    answers(monkeypatch, '9600')
    ia.set_web_server_port()
    answers(monkeypatch, '80')
    ia.set_web_server_port()
    assert isolated.get('web_port_start') == 9600
    answers(monkeypatch, 'Ada', 'ada@example.org')
    ia.set_author_info()
    answers(monkeypatch, 'info')
    ia.set_log_level()
    assert isolated.get('author_name') == 'Ada' and isolated.get('console_log_level') == 'INFO'


def test_export_and_menu_loop(isolated, monkeypatch, tmp_path):
    out = tmp_path / 'export.json'
    answers(monkeypatch, str(out))
    ia.export_configuration()
    assert json.loads(out.read_text())
    # walk through every entry of the menu, then leave
    answers(monkeypatch, '1', '', '8', '', 'x', '', '0')
    ia.interactive_configure_settings()
