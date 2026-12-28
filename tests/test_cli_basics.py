from importlib.metadata import version

from typer.testing import CliRunner

from mkdf.cli.parsers.main_parser import app

runner = CliRunner()


def test_version_flag():
    for flag in ("--version", "-V"):
        result = runner.invoke(app, [flag])
        assert result.exit_code == 0
        assert result.output.strip() == f"mkdf {version('mkdf')}"


def test_docker_next_steps_use_compose_v2(capsys):
    from mkdf.cli.ui.panels import print_success_confirmation

    print_success_confirmation("demo", "/tmp/demo", template_type="docker")
    out = capsys.readouterr().out
    assert "docker compose up -d" in out
    assert "docker-compose up" not in out
