import re


def slugify_project_name(name: str) -> str:
    """Make a name safe for Docker Compose identifiers (networks, containers, Traefik routers).

    Compose requires lowercase letters, digits, '-' and '_'; "Testage mkdf" -> "testage-mkdf".
    """
    slug = re.sub(r'[^a-z0-9_-]+', '-', (name or '').lower()).strip('-_')
    return slug or 'app'
