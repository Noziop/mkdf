from mkdf.templates.docker.base.service_template import DockerService
from mkdf.templates.docker.ports import get_service_port
from typing import Optional, List, Dict, Any


def _first_with_role(components: Optional[List[str]], role: str) -> Optional[str]:
    return next((c for c in components or [] if (get_service_port(c) and get_service_port(c).role == role)), None)


class NginxService(DockerService):
    def get_service_config(self, components: Optional[List[str]] = None) -> Dict[str, Any]:
        # services are named after their component (fastapi, react...), not "backend"/"frontend"
        depends_on = [c for c in (_first_with_role(components, 'backend'), _first_with_role(components, 'frontend')) if c]
        config = {
            'image': 'nginx:1.25-alpine',
            'container_name': '${PROJECT_NAME:-fullstack}-proxy',
            'ports': ['80:80'],
            'volumes': ['./nginx/nginx.conf:/etc/nginx/nginx.conf:ro'],
            'networks': ['app-network']
        }
        if depends_on:
            config['depends_on'] = depends_on
        return config

    def get_dockerfile_content(self) -> Optional[str]:
        return None

    def get_files(self, components: Optional[List[str]] = None) -> Dict[str, str]:
        backend = _first_with_role(components, 'backend')
        frontend = _first_with_role(components, 'frontend')
        locations = []
        if backend:
            port = get_service_port(backend).internal
            locations.append(f'''        location /api/ {{
            proxy_pass http://{backend}:{port};
        }}
''')
        if frontend:
            port = get_service_port(frontend).internal
            locations.append(f'''        location / {{
            proxy_pass http://{frontend}:{port};
        }}
''')
        if not locations:
            locations.append('''        location / {
            return 200 'nginx is running';
            add_header Content-Type text/plain;
        }
''')
        return {
            'nginx.conf': 'events {}\n\nhttp {\n    server {\n        listen 80;\n\n' + '\n'.join(locations) + '    }\n}\n'
        }
