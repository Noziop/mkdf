"""Single source of truth for the ports exposed by each Docker service.

role:     key looked up in the user's port_config (None = not configurable)
internal: port the process listens on inside the container
http:     True if Traefik can route plain HTTP to it (php-fpm cannot)
"""
from typing import Dict, NamedTuple, Optional


class ServicePort(NamedTuple):
    role: Optional[str]
    internal: int
    http: bool = True


SERVICE_PORTS: Dict[str, ServicePort] = {
    # backends
    'fastapi': ServicePort('backend', 8000),
    'django': ServicePort('backend', 8000),
    'symfony': ServicePort('backend', 8000),
    'flask': ServicePort('backend', 5000),
    'express': ServicePort('backend', 3000),
    'gofiber': ServicePort('backend', 3000),
    'laravel': ServicePort('backend', 9000, http=False),  # php-fpm, needs a web server in front
    # frontends
    'react': ServicePort('frontend', 3000),
    'vue': ServicePort('frontend', 3000),
    'nextjs': ServicePort('frontend', 3000),
    'nuxtjs': ServicePort('frontend', 3000),
    'angular': ServicePort('frontend', 4200),
    'svelte': ServicePort('frontend', 5173),
    # databases
    'postgresql': ServicePort('database', 5432, http=False),
    'mysql': ServicePort('database', 3306, http=False),
    'mariadb': ServicePort('database', 3306, http=False),
    'mongodb': ServicePort('database', 27017, http=False),
    # infrastructure
    'redis': ServicePort('redis', 6379, http=False),
    'prometheus': ServicePort('prometheus', 9090),
    'grafana': ServicePort('grafana', 3000),
}


def get_service_port(component: str) -> Optional[ServicePort]:
    return SERVICE_PORTS.get(component)
