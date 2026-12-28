import logging
import shutil
import subprocess

import pytest

logging.disable(logging.CRITICAL)

BASE_PORTS = {'subnet': '172.28.0.0/16'}
TRAEFIK_PORTS = {'traefik_port': 8080, 'traefik_https_port': 8443, 'traefik_dashboard_port': 8081}


@pytest.fixture(autouse=True)
def no_docker_side_effects(monkeypatch):
    """Port/subnet lookups must not depend on whatever runs on the machine."""
    monkeypatch.setattr('mkdf.utils.docker_reserved_ports', lambda: set())
    monkeypatch.setattr('mkdf.utils.find_free_subnet', lambda *a, **k: '172.28.0.0/16')


def docker_available() -> bool:
    if not shutil.which('docker'):
        return False
    try:
        return subprocess.run(['docker', 'compose', 'version'], capture_output=True, timeout=15).returncode == 0
    except (subprocess.SubprocessError, OSError):
        return False


requires_docker = pytest.mark.skipif(not docker_available(), reason='docker compose not available')
