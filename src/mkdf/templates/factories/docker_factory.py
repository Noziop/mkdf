import inspect
from typing import List, Dict, Any, Optional
from pathlib import Path
from ..docker.registry import get_service
from ..docker.ports import get_service_port
from ..docker.naming import slugify_project_name
from ..docker.healthchecks import get_healthcheck
import yaml
from .env_factory import EnvFactory
from ..docker.base.db_utils import detect_database_service, detect_all_database_services
from ...utils import find_free_port, find_free_subnet, is_port_free
from ...config.config_manager import ConfigManager
import ipaddress
import socket

config_manager = ConfigManager()

class PortConfig(dict):
    pass


class _ComposeDumper(yaml.SafeDumper):
    """Indent list items under their key, the usual docker-compose style."""
    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def dump_compose(data: Dict[str, Any]) -> str:
    return yaml.dump(data, Dumper=_ComposeDumper, sort_keys=False,
                     default_flow_style=False, allow_unicode=True, width=1000)

class DockerfileFactory:
    @staticmethod
    def create(component: str, components: Optional[List[str]] = None) -> Optional[str]:
        service = get_service(component)
        # most services have a fixed Dockerfile; a few (laravel + mongodb) depend on the other components
        if 'components' in inspect.signature(service.get_dockerfile_content).parameters:
            return service.get_dockerfile_content(components)
        return service.get_dockerfile_content()

ProjectStructure = Dict[str, Any]

# services/frontends/* use this placeholder; the real URL is only known once ports are allocated
API_URL_PLACEHOLDER = '__MKDF_API_URL__'

# published on 127.0.0.1 only (see DockerComposeFactory.create)
LOCAL_ONLY_SERVICES = frozenset({
    'postgresql', 'mysql', 'mariadb', 'mongodb', 'redis', 'rabbitmq', 'prometheus', 'grafana', 'loki', 'promtail',
})


def _local_only(mapping) -> str:
    mapping = str(mapping)
    return mapping if mapping.startswith('127.0.0.1:') else f"127.0.0.1:{mapping}"


class DockerComposeFactory:
    @staticmethod
    def create(
        components: Optional[List[str]] = None,
        project_name: Optional[str] = None,
        port_config: Optional[PortConfig] = None
    ) -> ProjectStructure:
        """Generate Docker template with configurable ports and subnet."""
        if not components:
            raise ValueError("A Docker stack needs at least one component, e.g. "
                             "'mkdf create my-stack docker fastapi vue postgresql'.")
        # celery needs its broker: add redis instead of generating an invalid compose file
        if 'celery' in components and 'redis' not in components:
            components = list(components) + ['redis']
        if project_name is None:
            project_name = "fullstack-app"
        # Directory names may contain spaces/uppercase; Compose identifiers may not.
        project_name = slugify_project_name(project_name)
        if port_config is None:
            port_config = {}

        # Identify backend, frontend, and database for port configuration
        backend_type = next((c for c in components if c in ['fastapi', 'flask', 'django', 'express']), None)
        frontend_type = next((c for c in components if c in ['vue', 'react', 'angular', 'svelte']), None)
        db_config = detect_database_service(components)
        database_type = db_config['service_name'] if db_config else None

        # Build port_config with defaults
        final_port_config = {
            'backend': port_config.get('backend'),
            'frontend': port_config.get('frontend'),
            'database': port_config.get('database'),
            'redis': port_config.get('redis'),
            # the interactive menu uses 'traefik' / 'traefik_dashboard'; accept both spellings
            'traefik_port': port_config.get('traefik_port', port_config.get('traefik')),
            'traefik_https_port': port_config.get('traefik_https_port'),
            'traefik_dashboard_port': port_config.get('traefik_dashboard_port', port_config.get('traefik_dashboard')),
            'subnet': port_config.get('subnet'),
            'prometheus': port_config.get('prometheus'),
            'grafana': port_config.get('grafana')
        }

        project_structure = {}
        docker_compose_services = {}
        docker_compose_volumes = {}
        network_name = f"{project_name}_app-network"
        
        network_config: Dict[str, Any] = {'driver': 'bridge'}
        if final_port_config.get('subnet'):
            network_config['ipam'] = {'config': [{'subnet': final_port_config['subnet']}]}
        docker_compose_networks = {network_name: network_config}
        used_host_ports = set()

        # .env file generation
        env_vars = [f'PROJECT_NAME={project_name}']
        
        # Handle multiple databases
        db_configs = detect_all_database_services(components)
        for db_config in db_configs:
            env_vars.extend(db_config['env_vars'])
            
            # Add DATABASE_URL for backends that need it
            if backend_type in ['fastapi', 'flask', 'django', 'express']:
                env_vars.append(f'DATABASE_URL={db_config["url_template"]}')
        
        if backend_type:
            env_vars.extend(['SECRET_KEY=your-super-secret-key-here', 'DEBUG=true'])

        project_structure['.env'] = "\n".join(EnvFactory.randomize_secrets(env_vars, components))


        for component in components:
            service = get_service(component)
            if service is None:
                raise ValueError(f"Service not found for component: {component}")
            service_config = service.get_service_config(components)

            # Apply port configuration (internal ports come from docker/ports.py)
            port_info = get_service_port(component)
            http_port = None  # internal port Traefik should route to

            if port_info and port_info.role:
                external_port = final_port_config.get(port_info.role)
                if external_port is None or int(external_port) in used_host_ports:
                    # not configured, or already taken by another service of the same role
                    external_port = find_free_port(int(external_port or port_info.internal))
                    while external_port in used_host_ports:
                        external_port = find_free_port(external_port + 1)
                external_port = int(external_port)
                used_host_ports.add(external_port)
                service_config['ports'] = [f"{external_port}:{port_info.internal}"]
                if port_info.http and port_info.role in ('backend', 'frontend'):
                    http_port = (port_info.role, port_info.internal)
            elif component == 'traefik':
                mappings = []
                for key, default, internal in (('traefik_port', 8080, 80),
                                               ('traefik_https_port', 8443, 443),
                                               ('traefik_dashboard_port', 8081, 8080)):
                    host = final_port_config.get(key)
                    if host is None or int(host) in used_host_ports:
                        host = find_free_port(int(host or default))
                        while host in used_host_ports:
                            host = find_free_port(host + 1)
                    host = int(host)
                    used_host_ports.add(host)
                    mappings.append(f"{host}:{internal}")
                service_config['ports'] = mappings

            elif service_config.get('ports'):
                # services without a configurable role (loki, rabbitmq, nginx...): keep their
                # preferred host port when free, otherwise pick the next free one
                remapped = []
                for mapping in service_config['ports']:
                    host, _, internal = str(mapping).rpartition(':')
                    preferred = int(host or internal)
                    if preferred < 1024:  # privileged: 80 -> 8080
                        preferred += 8000
                    if preferred in used_host_ports or not is_port_free(preferred):
                        preferred = find_free_port(preferred)
                        while preferred in used_host_ports:
                            preferred = find_free_port(preferred + 1)
                    used_host_ports.add(preferred)
                    remapped.append(f"{preferred}:{internal}")
                service_config['ports'] = remapped

            # databases, caches, queues, monitoring and the Traefik dashboard are for you, not for the
            # network: Docker publishes on every interface unless told otherwise
            if component in LOCAL_ONLY_SERVICES and service_config.get('ports'):
                service_config['ports'] = [_local_only(m) for m in service_config['ports']]
            elif component == 'traefik' and service_config.get('ports'):
                service_config['ports'] = [m if not str(m).endswith(':8080') else _local_only(m)
                                           for m in service_config['ports']]

            # Inject Traefik labels conditionally
            if 'traefik' in components and http_port:
                role, internal_port = http_port
                rule = f"Host(`{project_name}.localhost`)"
                if role == 'backend':
                    rule += " && PathPrefix(`/api`)"
                prefix = f"traefik.http.routers.{project_name}-{role}"
                service_config.setdefault('labels', []).extend([
                    "traefik.enable=true",
                    f"{prefix}.rule={rule}",
                    f"{prefix}.entrypoints=web",
                    f"traefik.http.services.{project_name}-{role}.loadbalancer.server.port={internal_port}",
                ])

            if 'networks' in service_config:
                service_config['networks'] = [network_name]

            healthcheck = get_healthcheck(component)
            if healthcheck and 'healthcheck' not in service_config:
                service_config['healthcheck'] = healthcheck

            docker_compose_services[component] = service_config

            if 'volumes' in service_config:
                for volume_mapping in service_config['volumes']:
                    if ':' in volume_mapping:
                        volume_name = volume_mapping.split(':')[0]
                        if not volume_name.startswith('.') and not volume_name.startswith('/'):
                            docker_compose_volumes[volume_name] = {}

            component_path = service_config.get('build', {}).get('context', f'./{component}').lstrip('./')
            files = service.get_files(components)
            
            
            for file_path, content in files.items():
                full_path = Path(component_path) / file_path
                current_dict = project_structure
                for i, part in enumerate(full_path.parts):
                    if i == len(full_path.parts) - 1:
                        current_dict[part] = content
                    else:
                        if part not in current_dict or not isinstance(current_dict[part], dict):
                            current_dict[part] = {}
                        current_dict = current_dict[part]

            dockerfile_content = DockerfileFactory.create(component, components)
            if dockerfile_content:
                dockerfile_path = Path(component_path) / 'Dockerfile'
                current_dict = project_structure
                for i, part in enumerate(dockerfile_path.parts):
                    if i == len(dockerfile_path.parts) - 1:
                        current_dict[part] = dockerfile_content
                    else:
                        if part not in current_dict or not isinstance(current_dict[part], dict):
                            current_dict[part] = {}
                        current_dict = current_dict[part]

        # --- Wire frontend <-> backend ---------------------------------------------------
        # A browser cannot resolve Docker service names, so the frontend must use a URL that is
        # reachable from the host: the Traefik hostname when present, else the published port.
        def _host_port(service_name: str) -> Optional[str]:
            ports = docker_compose_services.get(service_name, {}).get('ports') or []
            return str(ports[0]).split(':')[0] if ports else None

        def _role(component: str) -> Optional[str]:
            info = get_service_port(component)
            return info.role if info else None

        backend = next((c for c in components if _role(c) == 'backend'), None)
        frontends = [c for c in components if _role(c) == 'frontend']
        traefik_web = _host_port('traefik') if 'traefik' in docker_compose_services else None
        routed = bool(backend and any(str(l).startswith('traefik.enable') for l in
                                      docker_compose_services[backend].get('labels', [])))
        if backend and routed and traefik_web:
            api_base = f"http://{project_name}.localhost:{traefik_web}"
        elif backend and _host_port(backend):
            api_base = f"http://localhost:{_host_port(backend)}"
        else:
            api_base = "http://localhost"
        api_url = f"{api_base}/api"

        def _bake(node):
            if isinstance(node, dict):
                return {k: _bake(v) for k, v in node.items()}
            if isinstance(node, list):
                return [_bake(v) for v in node]
            if isinstance(node, str):
                return node.replace(API_URL_PLACEHOLDER, api_url)
            return node

        project_structure = _bake(project_structure)
        for cfg in docker_compose_services.values():
            if 'environment' in cfg:
                cfg['environment'] = _bake(cfg['environment'])

        if backend and frontends:
            origins = [f"http://localhost:{_host_port(f)}" for f in frontends if _host_port(f)]
            if routed and traefik_web:
                origins.append(f"http://{project_name}.localhost:{traefik_web}")
            if origins:
                docker_compose_services[backend].setdefault('environment', []).append(
                    "CORS_ORIGINS=" + ",".join(origins))

        # react-scripts' dev server opens its hot-reload WebSocket on the container's own port (3000)
        # unless told which port the browser really uses: the Traefik one when routed, else the published one.
        if 'react' in docker_compose_services:
            react = docker_compose_services['react']
            react_routed = any(str(l).startswith('traefik.enable') for l in react.get('labels', []))
            socket_port = traefik_web if (react_routed and traefik_web) else _host_port('react')
            if socket_port:
                react.setdefault('environment', []).append(f"WDS_SOCKET_PORT={socket_port}")

        # Wait for healthy dependencies instead of merely started ones
        for cfg in docker_compose_services.values():
            deps = cfg.get('depends_on')
            if isinstance(deps, list):
                cfg['depends_on'] = {
                    dep: {'condition': 'service_healthy' if 'healthcheck' in docker_compose_services.get(dep, {})
                          else 'service_started'}
                    for dep in deps
                }

        # Construct docker-compose.yml (no obsolete top-level 'version' key)
        compose: Dict[str, Any] = {'services': docker_compose_services}
        if docker_compose_volumes:
            compose['volumes'] = docker_compose_volumes
        compose['networks'] = docker_compose_networks
        project_structure['docker-compose.yml'] = dump_compose(compose)

        return project_structure