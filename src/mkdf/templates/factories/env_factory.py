import re
import secrets
from typing import List, Optional

from mkdf.templates.docker.base.db_utils import detect_all_database_services
from mkdf.templates.docker.naming import slugify_project_name


class EnvFactory:
    DOCKER_COMPONENT_CATEGORIES = {
        "Backend": ["fastapi", "flask", "express", "gofiber", "laravel", "django", "symfony"],
        "Frontend": ["vue", "react", "svelte", "angular", "nextjs", "nuxtjs"],
        "Fullstack": ["laravel", "django", "symfony"],
        "Database": ["postgresql", "mysql", "mariadb", "mongodb"],
        "Cache/Queue": ["redis", "celery", "rabbitmq"],
        "Proxy": ["nginx", "traefik"],
        "Monitoring": ["prometheus", "grafana", "loki", "promtail"]
    }

    SECRET_NAME = re.compile(r"(PASSWORD|SECRET_KEY)$")

    @staticmethod
    def randomize_secrets(env_vars: List[str], components: List[str]) -> List[str]:
        """Replace placeholder passwords and secret keys by random values, once per generated project.

        `password` / `your-super-secret-key-here` were identical in every project (and the databases
        were reachable from the network with them). URL-safe tokens keep the values valid inside
        connection URLs. Grafana and RabbitMQ get their own variable so their admin login is random too.
        """
        extra = []
        if "grafana" in components:
            extra.append("GRAFANA_ADMIN_PASSWORD=placeholder")
        if "rabbitmq" in components:
            extra.append("RABBITMQ_PASSWORD=placeholder")
        result = []
        for line in list(env_vars) + extra:
            name, sep, _ = line.partition("=")
            if sep and EnvFactory.SECRET_NAME.search(name):
                length = 48 if name.endswith("SECRET_KEY") else 24
                line = f"{name}={secrets.token_urlsafe(length)}"
            result.append(line)
        return result

    @staticmethod
    def generate(components: List[str], project_name: str) -> str:
        env_vars = [f'PROJECT_NAME={slugify_project_name(project_name)}']
        
        # Handle multiple databases
        db_configs = detect_all_database_services(components)
        for db_config in db_configs:
            env_vars.extend(db_config['env_vars'])

        backend_type = next((c for c in components if c in EnvFactory.DOCKER_COMPONENT_CATEGORIES["Backend"]), None)
        if backend_type:
            env_vars.extend(['SECRET_KEY=your-super-secret-key-here', 'DEBUG=true'])

        return "\n".join(EnvFactory.randomize_secrets(env_vars, components))

