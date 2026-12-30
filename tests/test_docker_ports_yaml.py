import unittest
import yaml
from mkdf.templates.factories.docker_factory import DockerComposeFactory

PORTS = {'subnet': '172.20.0.0/16', 'backend': 8800, 'frontend': 3300, 'database': 5500,
         'traefik_port': 8080, 'traefik_https_port': 8443, 'traefik_dashboard_port': 8081}


def compose(components):
    out = DockerComposeFactory.create(components, 'demo', dict(PORTS))
    return yaml.safe_load(out['docker-compose.yml'])


class TestComposePortsAndYaml(unittest.TestCase):
    def test_database_internal_ports(self):
        for db, internal in [('postgresql', 5432), ('mysql', 3306), ('mariadb', 3306), ('mongodb', 27017)]:
            services = compose(['fastapi', db])['services']
            self.assertEqual(services[db]['ports'], [f'127.0.0.1:5500:{internal}'])

    def test_backend_and_frontend_internal_ports(self):
        cases = {'fastapi': 8000, 'flask': 5000, 'express': 3000, 'django': 8000, 'symfony': 8000, 'gofiber': 3000}
        for backend, internal in cases.items():
            self.assertEqual(compose([backend])['services'][backend]['ports'], [f'8800:{internal}'])
        for frontend, internal in {'react': 3000, 'angular': 4200, 'svelte': 5173, 'nextjs': 3000}.items():
            self.assertEqual(compose([frontend])['services'][frontend]['ports'], [f'3300:{internal}'])

    def test_traefik_labels_use_real_internal_port(self):
        services = compose(['flask', 'traefik'])['services']
        self.assertIn('traefik.http.services.demo-backend.loadbalancer.server.port=5000', services['flask']['labels'])
        # a database is not HTTP: no router
        self.assertNotIn('labels', compose(['postgresql', 'traefik'])['services']['postgresql'])
        self.assertIn('traefik.http.services.demo-backend.loadbalancer.server.port=8000',
                      compose(['laravel', 'traefik'])['services']['laravel']['labels'])

    def test_same_role_gets_distinct_host_ports(self):
        services = compose(['flask', 'postgresql', 'mysql'])['services']
        hosts = [services[s]['ports'][0].split(':')[-2] for s in ('postgresql', 'mysql')]
        self.assertEqual(len(set(hosts)), 2)

    def test_yaml_is_valid_without_version_key(self):
        data = compose(['fastapi', 'postgresql', 'traefik'])
        self.assertNotIn('version', data)
        self.assertEqual(set(data), {'services', 'volumes', 'networks'})
        self.assertEqual(data['networks']['demo_app-network']['ipam']['config'][0]['subnet'], '172.20.0.0/16')


if __name__ == '__main__':
    unittest.main()
