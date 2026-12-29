import typer
from importlib.metadata import PackageNotFoundError, version as _pkg_version
from typing import Optional, List

from ..commands.create import create_command
from ..commands.interactive import interactive_command

app = typer.Typer(
    name="mkdf",
    help="MKDF - Professional project structure creator.",
    # one paragraph per example: the help renderer re-wraps single newlines into one paragraph
    epilog=(
        "Examples:\n\n"
        "mkdf myapp/{src/,docs/readme.md}   # direct structure creation\n\n"
        "mkdf create myapp fastapi          # create from a template\n\n"
        "mkdf web                           # start the web interface (web stop|status)\n\n"
        "mkdf -i                            # interactive mode\n\n"
        "COMMAND is optional: without it you can use patterns or interactive mode."
    ),
    add_completion=False,
    invoke_without_command=True,
)

def _check_subnet(value: Optional[str]) -> Optional[str]:
    """--subnet must be an IPv4 network such as 172.20.0.0/16 (it goes into docker-compose.yml as is)."""
    if value is None:
        return value
    import ipaddress
    if '/' not in value:
        raise typer.BadParameter(f"'{value}' has no prefix length. Example: 172.20.0.0/16")
    try:
        net = ipaddress.ip_network(value, strict=True)
    except ValueError as e:
        raise typer.BadParameter(f"'{value}' is not a valid network ({e}). Example: 172.20.0.0/16")
    if net.version != 4:
        raise typer.BadParameter("only IPv4 subnets are supported. Example: 172.20.0.0/16")
    return str(net)


def _version_callback(value: bool):
    if value:
        try:
            typer.echo(f"mkdf {_pkg_version('mkdf')}")
        except PackageNotFoundError:
            typer.echo("mkdf (version unknown: package not installed)")
        raise typer.Exit()


@app.command()
def create(
    project_name: Optional[str] = typer.Argument(None, help="Project name (optional - launches guided mode if omitted)"),
    template_or_combo: Optional[str] = typer.Argument(None, help="Template name or 'docker' for combo"),
    components: Optional[List[str]] = typer.Argument(None, help="Docker components for combo"),
    force: bool = typer.Option(
        False, "--force", "-f", help="Force overwrite existing files"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    backend_port: int = typer.Option(None, "--backend-port", min=1024, max=65535, help="Backend service port"),
    frontend_port: int = typer.Option(None, "--frontend-port", min=1024, max=65535, help="Frontend service port"),
    db_port: int = typer.Option(None, "--db-port", min=1024, max=65535, help="Database port (auto-detect if not specified)"),
    redis_port: int = typer.Option(None, "--redis-port", min=1024, max=65535, help="Redis port"),
    subnet: str = typer.Option(None, "--subnet", callback=_check_subnet, help="Docker network subnet, e.g. 172.20.0.0/16 (a free one is chosen if omitted)"),
    prometheus_port: int = typer.Option(None, "--prometheus-port", min=1024, max=65535, help="Prometheus port"),
    grafana_port: int = typer.Option(None, "--grafana-port", min=1024, max=65535, help="Grafana port"),
    traefik_port: int = typer.Option(None, "--traefik-port", min=1024, max=65535, help="Traefik HTTP port"),
    traefik_https_port: int = typer.Option(None, "--traefik-https-port", min=1024, max=65535, help="Traefik HTTPS port"),
    traefik_dashboard_port: int = typer.Option(None, "--traefik-dashboard-port", min=1024, max=65535, help="Traefik dashboard port"),
    git: bool = typer.Option(False, "--git", help="Initialise a local git repository with an initial commit (no GitHub; implied by --github)"),
    github: bool = typer.Option(False, "--github", help="Create a GitHub repository for the project (needs git and gh; private unless --public)"),
    public: bool = typer.Option(False, "--public", help="With --github: make the repository public"),
    org: str = typer.Option(None, "--org", help="Create the GitHub repository in this organisation (implies --github)"),
):
    """
    Create a new project from template or Docker combo.

    Examples:
        mkdf create                           # Guided mode (interactive prompts)
        mkdf create myapp simple              # Expert mode (direct creation)  
        mkdf create myapi docker fastapi vue  # Expert mode (Docker combo)
    """
    create_command(
        project_name,
        template_or_combo,
        components,
        force,
        verbose,
        backend_port,
        frontend_port,
        db_port,
        redis_port,
        subnet,
        prometheus_port,
        grafana_port,
        traefik_port,
        traefik_https_port,
        traefik_dashboard_port,
        github=github,
        git=git,
        public=public,
        org=org,
    )

@app.callback()
def main(
    ctx: typer.Context,
    i: bool = typer.Option(False, "-i", "--interactive", help="Launch interactive mode"),
    version: bool = typer.Option(
        None, "--version", "-V", callback=_version_callback, is_eager=True,
        help="Show the version and exit",
    ),
):
    """MKDF - Professional project structure creator.
    This tool allows you to create complex project structures with ease, using templates or Docker combos.
    mkdf can also be used in interactive mode for guided project creation.
    usage: mdkf => launch interactive mode
    usage: mkdf create <project_name> <template_or_combo> [components...] => create a new project from template or Docker combo
    usage: mkdf web => launch the web interface for MKDF
    """
    if ctx.invoked_subcommand is not None:
        return
    if i:
        interactive_command()
        raise typer.Exit()
    interactive_command()
    raise typer.Exit()
