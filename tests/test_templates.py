"""Static checks on generated files: they must at least be syntactically valid."""
import ast
import json

import pytest
import yaml

from mkdf.templates.factories.docker_factory import DockerComposeFactory
from tests.conftest import BASE_PORTS


def flatten(tree, prefix=''):
    for name, content in tree.items():
        path = f'{prefix}{name}'
        if isinstance(content, dict):
            yield from flatten(content, path + '/')
        else:
            yield path, content


def generate(components):
    return dict(flatten(DockerComposeFactory.create(components, 'demo', dict(BASE_PORTS))))


ALL = [
    ['fastapi', 'postgresql'], ['flask', 'mongodb'], ['django', 'postgresql'], ['django', 'mongodb'],
    ['express', 'redis'], ['gofiber', 'postgresql'], ['symfony', 'mariadb'], ['laravel', 'mysql'],
    ['react'], ['vue'], ['svelte'], ['nextjs'], ['nuxtjs'], ['angular'],
    ['fastapi', 'postgresql', 'traefik', 'prometheus', 'grafana', 'loki', 'promtail'],
]


@pytest.mark.parametrize('components', ALL, ids=lambda c: '+'.join(c))
def test_generated_files_parse(components):
    for path, content in generate(components).items():
        assert isinstance(content, str) and content.strip() != '' or path.endswith('__init__.py'), path
        if path.endswith('.json'):
            json.loads(content)
        elif path.endswith('.py'):
            ast.parse(content, path)
        elif path.endswith(('.yml', '.yaml')):
            yaml.safe_load(content)


@pytest.mark.parametrize('db', ['postgresql', 'mysql', 'mariadb', 'mongodb'])
@pytest.mark.parametrize('backend', ['fastapi', 'flask', 'django', 'express', 'gofiber', 'laravel', 'symfony'])
def test_every_backend_database_pair_generates(backend, db):
    # regression: django+mongodb and flask+mongodb raised KeyError
    files = generate([backend, db])
    assert files


def test_django_settings_match_the_database():
    assert 'django.db.backends.postgresql' in generate(['django', 'postgresql'])['backend/myproject/settings.py']
    assert 'django.db.backends.mysql' in generate(['django', 'mariadb'])['backend/myproject/settings.py']
    assert 'django_mongodb_backend' in generate(['django', 'mongodb'])['backend/myproject/settings.py']
    assert "'corsheaders'" in generate(['django'])['backend/myproject/settings.py']


def test_gofiber_go_mod_is_valid():
    # regression: "require <module>" without a version made `go mod download` fail
    go_mod = generate(['gofiber', 'postgresql'])['backend/go.mod']
    for line in go_mod.splitlines():
        if line.startswith('require'):
            assert len(line.split()) == 3
    main_go = generate(['gofiber', 'postgresql'])['backend/main.go']
    assert '_ "gorm.io/driver/postgres"' in main_go  # blank import: nothing unused
    assert 'go mod tidy' in DockerComposeFactory.create(['gofiber'], 'demo', BASE_PORTS)['backend']['Dockerfile']


def test_symfony_has_a_runnable_skeleton():
    files = generate(['symfony', 'mariadb'])
    for needed in ('backend/public/index.php', 'backend/src/Kernel.php', 'backend/config/bundles.php'):
        assert needed in files
    composer = json.loads(files['backend/composer.json'])
    assert composer['config']['allow-plugins']['symfony/flex'] is True


def test_laravel_targets_a_supported_version():
    composer = json.loads(generate(['laravel', 'mysql'])['backend/composer.json'])
    assert composer['require']['laravel/framework'] == '^12.0'
    assert 'DB_HOST=mysql' in generate(['laravel', 'mysql'])['backend/.env']


def test_angular_has_a_workspace():
    files = generate(['angular'])
    for needed in ('frontend/angular.json', 'frontend/tsconfig.json', 'frontend/src/index.html'):
        assert needed in files
    assert "from './app.component'" in files['frontend/src/app/app.module.ts']
    assert '{{ title }}' in files['frontend/src/app/app.component.ts']


def test_svelte_has_an_entrypoint_and_binds_all_interfaces():
    files = generate(['svelte'])
    assert 'frontend/index.html' in files and 'frontend/src/main.js' in files
    assert '"--host", "0.0.0.0"' in DockerComposeFactory.create(['svelte'], 'demo', BASE_PORTS)['frontend']['Dockerfile']


def test_nuxt_does_not_depend_on_latest():
    package = json.loads(generate(['nuxtjs'])['frontend/package.json'])
    assert 'latest' not in str(package)
    assert 'node:20' in DockerComposeFactory.create(['nuxtjs'], 'demo', BASE_PORTS)['frontend']['Dockerfile']


def test_grafana_datasources_is_valid_yaml():
    # regression: JSON was pasted under "datasources:"
    files = generate(['prometheus', 'loki', 'grafana'])
    data = yaml.safe_load(files['grafana/datasources.yaml'])
    assert [d['name'] for d in data['datasources']] == ['Prometheus', 'Loki']


def test_symfony_cors_subscriber():
    files = generate(['symfony', 'mariadb'])
    cors = files['backend/src/EventSubscriber/CorsSubscriber.php']
    assert 'namespace App\\EventSubscriber;' in cors
    assert "getenv('CORS_ORIGINS')" in cors
    for header in ('Access-Control-Allow-Origin', 'Access-Control-Allow-Methods', 'Access-Control-Allow-Headers'):
        assert header in cors
    assert "'OPTIONS'" in cors  # preflight requests are answered
