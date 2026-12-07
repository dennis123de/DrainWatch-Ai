"""Smoke tests for the drainwatch-geo CLI."""

from typer.testing import CliRunner

from drainwatch_geo.cli import app

runner = CliRunner()


def test_cli_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "fetch-dem" in result.stdout
    assert "criticality" in result.stdout


def test_cli_subcommands_run() -> None:
    for cmd in ["fetch-dem", "fetch-buildings", "flow", "criticality", "export"]:
        result = runner.invoke(app, [cmd])
        assert result.exit_code == 0
        assert "[STUB]" in result.stdout
