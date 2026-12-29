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


def test_creating_a_docker_stack_prints_no_info_logs(tmp_path):
    """Port/subnet discovery is internal detail: no 'INFO - Found free port' noise."""
    import subprocess, sys
    r = subprocess.run(
        [sys.executable, "-m", "mkdf.main", "create", "quiet", "docker", "fastapi", "vue", "postgresql"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Found free port" not in r.stdout + r.stderr
    assert (tmp_path / "quiet" / "docker-compose.yml").is_file()
