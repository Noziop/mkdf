"""Every generated docker-compose.yml must be accepted by `docker compose config`."""
import itertools
import subprocess

import pytest

from mkdf.templates.factories.docker_factory import DockerComposeFactory
from tests.conftest import BASE_PORTS, TRAEFIK_PORTS, requires_docker

BACKENDS = ['fastapi', 'flask', 'django', 'express', 'gofiber', 'laravel', 'symfony']
DATABASES = [None, 'postgresql', 'mysql', 'mariadb', 'mongodb']
FRONTENDS = [None, 'react', 'vue', 'nextjs', 'angular', 'svelte', 'nuxtjs']
INFRA = [[], ['redis', 'traefik'], ['prometheus', 'grafana', 'loki', 'promtail'], ['rabbitmq', 'nginx']]

# every backend x database, every frontend x infra (keeps the run well under a minute)
COMBOS = (
    [[b] + ([d] if d else []) for b, d in itertools.product(BACKENDS, DATABASES)]
    + [['fastapi', 'postgresql', f] + i for f, i in itertools.product(FRONTENDS[1:], INFRA)]
    + [[b, 'postgresql', 'react', 'traefik'] for b in BACKENDS]
)


@requires_docker
@pytest.mark.docker
@pytest.mark.parametrize('with_ports', [True, False], ids=['ports-given', 'ports-defaulted'])
@pytest.mark.parametrize('components', COMBOS, ids=lambda c: '+'.join(c))
def test_compose_config_accepts_output(tmp_path, components, with_ports):
    ports = {**BASE_PORTS, **(TRAEFIK_PORTS if with_ports else {})}
    result = DockerComposeFactory.create(components, 'Test Project', ports)
    (tmp_path / 'docker-compose.yml').write_text(result['docker-compose.yml'])
    (tmp_path / '.env').write_text(result['.env'])
    proc = subprocess.run(['docker', 'compose', 'config', '-q'], cwd=tmp_path, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
