from typing import List, Dict, Any, Optional
from pathlib import Path
from ..docker.registry import get_service
from ..docker.ports import get_service_port
from ..docker.naming import slugify_project_name
import yaml
from ..docker.base.db_utils import detect_database_service, detect_all_database_services
from ...utils import find_free_port, find_free_subnet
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
        return service.get_dockerfile_content()

ProjectStructure = Dict[str, Any]

class DockerComposeFactory:
    @staticmethod
    def create(
        components: Optional[List[str]] = None,
        project_name: Optional[str] = None,
        port_config: Optional[PortConfig] = None
    ) -> ProjectStructure:
        """Generate Docker template with configurable ports and subnet."""
        if components is None:
            components = []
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
            'traefik_port': port_config.get('traefik_port'),
            'traefik_https_port': port_config.get('traefik_https_port'),
            'traefik_dashboard_port': port_config.get('traefik_dashboard_port'),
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

        project_structure['.env'] = "\n".join(env_vars)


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
                service_config['ports'] = [
                    f"{final_port_config.get('traefik_port')}:80",
                    f"{final_port_config.get('traefik_https_port')}:443",
                    f"{final_port_config.get('traefik_dashboard_port')}:8080"
                ]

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

        # Construct docker-compose.yml (no obsolete top-level 'version' key)
        compose: Dict[str, Any] = {'services': docker_compose_services}
        if docker_compose_volumes:
            compose['volumes'] = docker_compose_volumes
        compose['networks'] = docker_compose_networks
        project_structure['docker-compose.yml'] = dump_compose(compose)

        return project_structure