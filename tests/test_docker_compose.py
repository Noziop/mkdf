import pytest
import yaml

from mkdf.templates.docker.ports import SERVICE_PORTS
from mkdf.templates.factories.docker_factory import API_URL_PLACEHOLDER, DockerComposeFactory
from tests.conftest import BASE_PORTS, TRAEFIK_PORTS


def build(components, name='demo', **ports):
    result = DockerComposeFactory.create(components, name, {**BASE_PORTS, **ports})
    return result, yaml.safe_load(result['docker-compose.yml'])


def host_port(service):
    return int(service['ports'][0].split(':')[-2])


def test_yaml_shape():
    result, compose = build(['fastapi', 'postgresql'])
    assert 'version' not in compose  # obsolete top-level key
    assert set(compose) == {'services', 'volumes', 'networks'}
    assert compose['networks']['demo_app-network']['ipam']['config'][0]['subnet'] == '172.28.0.0/16'


def test_no_subnet_means_no_ipam():
    result = DockerComposeFactory.create(['fastapi'], 'demo', {})
    assert 'ipam' not in yaml.safe_load(result['docker-compose.yml'])['networks']['demo_app-network']


@pytest.mark.parametrize('name', ['Testage mkdf', 'My App', 'UPPER', 'a/b'])
def test_project_name_is_slugified(name):
    # regression: "Testage mkdf" produced an invalid network name
    result, compose = build(['fastapi', 'vue', 'traefik'], name)
    slug = result['.env'].splitlines()[0].split('=', 1)[1]
    assert slug == slug.lower() and ' ' not in slug and '/' not in slug
    assert f'{slug}_app-network' in compose['networks']
    for label in compose['services']['fastapi']['labels']:
        assert ' ' not in label.split('=', 1)[0], label  # label keys (router names) must be clean


@pytest.mark.parametrize('db, internal', [('postgresql', 5432), ('mysql', 3306), ('mariadb', 3306), ('mongodb', 27017)])
def test_database_port_mapping(db, internal):
    _, compose = build(['fastapi', db], database=5500)
    assert compose['services'][db]['ports'] == [f'127.0.0.1:5500:{internal}']


@pytest.mark.parametrize('component', [c for c, i in SERVICE_PORTS.items() if i.role in ('backend', 'frontend')])
def test_app_services_map_their_real_internal_port(component):
    _, compose = build([component], backend=8800, frontend=3300)
    expected_host = 8800 if SERVICE_PORTS[component].role == 'backend' else 3300
    assert compose['services'][component]['ports'] == [f'{expected_host}:{SERVICE_PORTS[component].internal}']


def test_traefik_ports_never_none_when_not_configured():
    # regression: the interactive menu used other key names -> "None:80" -> "invalid hostPort: None"
    _, compose = build(['fastapi', 'traefik'])
    for mapping in compose['services']['traefik']['ports']:
        assert 'None' not in mapping and mapping.split(':')[-2].isdigit()


def test_traefik_accepts_interactive_menu_keys():
    _, compose = build(['fastapi', 'traefik'], traefik=9080, traefik_dashboard=9090, traefik_https_port=9443)
    assert compose['services']['traefik']['ports'] == ['9080:80', '9443:443', '127.0.0.1:9090:8080']


def test_traefik_labels_use_real_internal_port_and_skip_non_http():
    _, compose = build(['flask', 'laravel', 'postgresql', 'traefik'], **TRAEFIK_PORTS)
    assert any(l.endswith('server.port=5000') for l in compose['services']['flask']['labels'])
    assert 'labels' not in compose['services']['postgresql']
    # laravel now serves HTTP itself (php -S on 8000), so it is routable like the other backends
    assert any(l.endswith('server.port=8000') for l in compose['services']['laravel']['labels'])


def test_same_role_gets_distinct_host_ports():
    _, compose = build(['flask', 'postgresql', 'mysql'])
    assert host_port(compose['services']['postgresql']) != host_port(compose['services']['mysql'])


def test_fixed_ports_are_remapped_when_taken(monkeypatch):
    # regression: loki 3100:3100 collided with another project
    taken = lambda p, *a: p != 3100
    monkeypatch.setattr('mkdf.templates.factories.docker_factory.is_port_free', taken)
    monkeypatch.setattr('mkdf.utils.is_port_free', taken)
    _, compose = build(['loki'])
    assert host_port(compose['services']['loki']) != 3100


def test_privileged_default_ports_are_shifted():
    _, compose = build(['nginx'])
    assert host_port(compose['services']['nginx']) >= 1024


@pytest.mark.parametrize('db', ['postgresql', 'mysql', 'mariadb', 'mongodb'])
def test_databases_have_healthchecks_and_dependants_wait(db):
    _, compose = build(['fastapi', db])
    assert 'healthcheck' in compose['services'][db]
    assert compose['services']['fastapi']['depends_on'] == {db: {'condition': 'service_healthy'}}


def test_non_stateful_dependencies_only_wait_for_start():
    _, compose = build(['prometheus', 'loki', 'grafana'])
    assert compose['services']['grafana']['depends_on']['prometheus'] == {'condition': 'service_started'}


@pytest.mark.parametrize('frontend', ['react', 'vue', 'svelte', 'nextjs', 'nuxtjs', 'angular'])
def test_node_modules_survive_the_bind_mount(frontend):
    # regression: "vite: not found" because ./frontend:/app hid node_modules
    _, compose = build([frontend])
    assert '/app/node_modules' in compose['services'][frontend]['volumes']


@pytest.mark.parametrize('backend, vendor', [('symfony', '/app/vendor'), ('laravel', '/var/www/html/vendor')])
def test_php_vendor_survives_the_bind_mount(backend, vendor):
    _, compose = build([backend])
    assert vendor in compose['services'][backend]['volumes']


def test_react_hot_reload_socket_uses_the_port_the_browser_uses():
    # regression: the dev server opened ws://localhost:3000/ws, refused as soon as the host port differs
    _, compose = build(['fastapi', 'react'], backend=8800, frontend=3300)
    assert 'WDS_SOCKET_PORT=3300' in compose['services']['react']['environment']
    _, routed = build(['fastapi', 'react', 'traefik'], **TRAEFIK_PORTS)
    port = routed['services']['traefik']['ports'][0].split(':')[0]
    assert f'WDS_SOCKET_PORT={port}' in routed['services']['react']['environment']


# ----- frontend <-> backend wiring -------------------------------------------------------------

FRONTENDS = ['react', 'vue', 'svelte', 'nextjs', 'nuxtjs', 'angular']
API_ENV = {'react': 'REACT_APP_API_URL', 'vue': 'VITE_API_URL', 'svelte': 'VITE_API_URL',
           'nextjs': 'NEXT_PUBLIC_API_URL', 'nuxtjs': 'NUXT_PUBLIC_API_URL', 'angular': 'NG_APP_API_URL'}


@pytest.mark.parametrize('frontend', FRONTENDS)
def test_frontend_gets_a_url_reachable_from_the_host(frontend):
    result, compose = build(['fastapi', frontend], backend=8800, frontend=3300)
    env = dict(e.split('=', 1) for e in compose['services'][frontend]['environment'])
    # a browser cannot resolve Docker service names nor the in-container port
    assert env[API_ENV[frontend]] == 'http://localhost:8800/api'
    assert API_URL_PLACEHOLDER not in str(result)


@pytest.mark.parametrize('backend', ['fastapi', 'flask', 'express', 'gofiber', 'django'])
def test_wiring_uses_the_published_backend_port_not_a_hardcoded_8000(backend):
    _, compose = build([backend, 'vue'], backend=8801, frontend=3301)
    env = dict(e.split('=', 1) for e in compose['services']['vue']['environment'])
    assert env['VITE_API_URL'] == 'http://localhost:8801/api'
    assert f'CORS_ORIGINS=http://localhost:3301' in compose['services'][backend]['environment']


def test_wiring_through_traefik():
    _, compose = build(['express', 'vue', 'traefik'], backend=8801, frontend=3301, **TRAEFIK_PORTS)
    env = dict(e.split('=', 1) for e in compose['services']['vue']['environment'])
    assert env['VITE_API_URL'] == 'http://demo.localhost:8080/api'
    cors = [e for e in compose['services']['express']['environment'] if e.startswith('CORS_ORIGINS=')][0]
    assert 'http://localhost:3301' in cors and 'http://demo.localhost:8080' in cors


def test_angular_source_has_the_baked_url():
    # Angular cannot read process env in the browser, so the URL is written in the source
    result, _ = build(['fastapi', 'angular'], backend=8800)
    assert "apiUrl = 'http://localhost:8800/api'" in result['frontend']['src']['app']['app.component.ts']


@pytest.mark.parametrize('frontend', FRONTENDS)
def test_frontends_really_call_the_health_endpoint(frontend):
    result, _ = build(['fastapi', frontend])
    blob = str(result['frontend'])
    assert '/health' in blob and 'fetch(' in blob


def test_no_backend_leaves_no_placeholder():
    result, compose = build(['react'])
    assert API_URL_PLACEHOLDER not in str(result)
    assert API_URL_PLACEHOLDER not in str(compose)


@pytest.mark.parametrize('backend', ['fastapi', 'flask', 'express', 'gofiber', 'django', 'symfony'])
def test_every_backend_exposes_api_health(backend):
    result, _ = build([backend])
    assert 'api/health' in str(result['backend'])  # django declares it as path('api/health')


def test_unknown_service_raises():
    with pytest.raises(ValueError):
        DockerComposeFactory.create(['nope'], 'demo', BASE_PORTS)


# ----- files that compose bind-mounts must really be generated ---------------------------------

def _exists(tree, relative_path):
    node = tree
    for part in [p for p in relative_path.split('/') if p not in ('', '.')]:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


@pytest.mark.parametrize('components', [
    ['fastapi', 'react', 'nginx'], ['nginx'], ['fastapi', 'postgresql', 'traefik'],
    ['fastapi', 'prometheus', 'grafana', 'loki', 'promtail'], ['express', 'redis', 'rabbitmq'],
], ids=lambda c: '+'.join(c))
def test_every_bind_mounted_file_is_generated(components):
    # regression: nginx mounted ./nginx.conf but the file lives in nginx/ (docker would create a directory)
    result, compose = build(components)
    for name, service in compose['services'].items():
        for volume in service.get('volumes', []):
            source = volume.split(':')[0]
            if source.startswith('./') and '.' in source.rsplit('/', 1)[-1]:  # a file, not a directory
                assert _exists(result, source), f'{name}: {source} is mounted but not generated'


def test_every_depends_on_target_exists():
    # regression: nginx depended on services named "backend"/"frontend"
    for components in (['fastapi', 'react', 'nginx'], ['flask', 'vue', 'traefik', 'grafana', 'prometheus', 'loki']):
        _, compose = build(components)
        for name, service in compose['services'].items():
            for dependency in service.get('depends_on', {}):
                assert dependency in compose['services'], f'{name} -> {dependency}'


def test_nginx_proxies_to_the_real_services():
    result, _ = build(['flask', 'angular', 'nginx'])
    conf = result['nginx']['nginx.conf']
    assert 'proxy_pass http://flask:5000' in conf and 'proxy_pass http://angular:4200' in conf


def test_celery_pulls_in_redis_so_the_compose_is_valid():
    compose = yaml.safe_load(DockerComposeFactory.create(["fastapi", "celery"], "demo", dict(BASE_PORTS))["docker-compose.yml"])
    assert "redis" in compose["services"]
    assert "redis" in compose["services"]["celery"]["depends_on"]


def test_celery_with_explicit_redis_is_not_duplicated():
    compose = yaml.safe_load(DockerComposeFactory.create(["fastapi", "redis", "celery"], "demo", dict(BASE_PORTS))["docker-compose.yml"])
    assert list(compose["services"]).count("redis") == 1
