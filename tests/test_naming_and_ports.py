import json
import subprocess

import pytest

from mkdf import utils
from mkdf.templates.docker.naming import slugify_project_name
from mkdf.templates.docker.ports import SERVICE_PORTS


@pytest.mark.parametrize('name, slug', [
    ('Testage mkdf', 'testage-mkdf'),
    ('My_App-2', 'my_app-2'),
    ('  spaced   out  ', 'spaced-out'),
    ('Ünï/code!', 'n-code'),
    ('', 'app'),
    ('***', 'app'),
])
def test_slugify_project_name(name, slug):
    assert slugify_project_name(name) == slug


def test_every_service_port_is_valid():
    for name, info in SERVICE_PORTS.items():
        assert 0 < info.internal < 65536, name


def test_database_internal_ports_are_correct():
    # regression: every database used to be mapped to 5432
    assert SERVICE_PORTS['mysql'].internal == 3306
    assert SERVICE_PORTS['mariadb'].internal == 3306
    assert SERVICE_PORTS['mongodb'].internal == 27017
    assert SERVICE_PORTS['postgresql'].internal == 5432


def test_docker_reserved_ports_reads_port_bindings(monkeypatch):
    # regression: a crashed container still reserves its host port in Docker
    monkeypatch.undo()  # drop the autouse stub for this test

    def fake_run(cmd, **kwargs):
        if cmd[:3] == ['docker', 'ps', '-a']:
            return subprocess.CompletedProcess(cmd, 0, stdout='abc\ndef\n')
        bindings = [{'8000/tcp': [{'HostIp': '', 'HostPort': '8000'}]}, {}, None]
        return subprocess.CompletedProcess(cmd, 0, stdout='\n'.join(json.dumps(b) for b in bindings))

    monkeypatch.setattr(utils.subprocess, 'run', fake_run)
    assert utils.docker_reserved_ports() == {8000}


def test_docker_reserved_ports_without_docker(monkeypatch):
    monkeypatch.undo()

    def boom(*a, **k):
        raise FileNotFoundError('docker')

    monkeypatch.setattr(utils.subprocess, 'run', boom)
    assert utils.docker_reserved_ports() == set()


def test_find_free_port_skips_docker_reserved(monkeypatch):
    monkeypatch.setattr(utils, 'docker_reserved_ports', lambda: {18000, 18001})
    assert utils.find_free_port(18000) >= 18002
