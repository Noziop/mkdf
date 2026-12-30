"""Generated stacks must not ship shared default passwords nor expose data services on every interface."""
import re

import pytest
import yaml

from mkdf.templates.factories.docker_factory import DockerComposeFactory
from tests.conftest import BASE_PORTS, TRAEFIK_PORTS

ALL = ['fastapi', 'vue', 'postgresql', 'mysql', 'mariadb', 'mongodb', 'redis', 'rabbitmq',
       'prometheus', 'grafana', 'loki', 'promtail', 'traefik']
LOCAL = ['postgresql', 'mysql', 'mariadb', 'mongodb', 'redis', 'rabbitmq', 'prometheus', 'grafana', 'loki']
PLACEHOLDERS = {'password', 'rootpassword', 'your-super-secret-key-here', 'admin'}


def build(components):
    out = DockerComposeFactory.create(components, 'demo', {**BASE_PORTS, **TRAEFIK_PORTS})
    return out, yaml.safe_load(out['docker-compose.yml'])


def env_of(out):
    return dict(l.split('=', 1) for l in out['.env'].splitlines() if '=' in l)


def test_secrets_are_random_and_not_placeholders():
    env = env_of(build(ALL)[0])
    secrets_ = {k: v for k, v in env.items() if re.search(r'(PASSWORD|SECRET_KEY)$', k)}
    assert {'POSTGRES_PASSWORD', 'MYSQL_ROOT_PASSWORD', 'SECRET_KEY', 'GRAFANA_ADMIN_PASSWORD',
            'RABBITMQ_PASSWORD'} <= set(secrets_)
    assert not PLACEHOLDERS & set(secrets_.values())
    assert len(set(secrets_.values())) == len(secrets_)  # never shared between services
    assert all(len(v) >= 20 and re.fullmatch(r'[A-Za-z0-9_-]+', v) for v in secrets_.values())  # URL-safe


def test_secrets_differ_between_generations():
    assert env_of(build(['fastapi', 'postgresql'])[0])['POSTGRES_PASSWORD'] != \
        env_of(build(['fastapi', 'postgresql'])[0])['POSTGRES_PASSWORD']


@pytest.mark.parametrize('service', LOCAL)
def test_data_and_monitoring_ports_are_local_only(service):
    _, compose = build(ALL)
    assert compose['services'][service]['ports']
    assert all(p.startswith('127.0.0.1:') for p in compose['services'][service]['ports'])


def test_app_ports_stay_reachable_and_traefik_dashboard_is_local():
    _, compose = build(ALL)
    for service in ('fastapi', 'vue'):
        assert not any(p.startswith('127.0.0.1') for p in compose['services'][service]['ports'])
    ports = compose['services']['traefik']['ports']
    assert [p for p in ports if p.endswith(':8080')][0].startswith('127.0.0.1:')
    assert not any(p.startswith('127.0.0.1') for p in ports if not p.endswith(':8080'))


def test_grafana_reads_its_password_from_env():
    _, compose = build(['grafana'])
    assert any('GRAFANA_ADMIN_PASSWORD' in e for e in compose['services']['grafana']['environment'])
