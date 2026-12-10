"""Smoke tests for the drainwatch-geo CLI."""

from typer.testing import CliRunner

from drainwatch_geo.cli import app

runner = CliRunner()


def test_cli_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "fetch-dem" in result.stdout
    assert "fetch-drains" in result.stdout
    assert "criticality" in result.stdout


def test_remaining_cli_subcommands_run(monkeypatch) -> None:
    from drainwatch_geo import cli

    monkeypatch.setattr(cli, "_compute_flow", lambda *args: print("[STUB]"))
    monkeypatch.setattr(cli, "_compute_exposure_proxy", lambda *args: print("[STUB]"))
    monkeypatch.setattr(cli, "_fetch_drains", lambda *args: print("[STUB]"))
    monkeypatch.setattr(cli, "_compute_criticality", lambda *args: print("[STUB]"))
    monkeypatch.setattr(cli, "_export_outputs", lambda *args: print("[STUB]"))
    for cmd in ["fetch-drains", "flow", "exposure-proxy", "criticality", "export"]:
        result = runner.invoke(app, [cmd])
        assert result.exit_code == 0
        assert "[STUB]" in result.stdout


def test_fetch_commands_delegate_to_pipeline(tmp_path, monkeypatch) -> None:
    from drainwatch_geo import cli

    calls = []
    monkeypatch.setattr(cli, "_fetch_dem", lambda *args: calls.append(("dem", args)))
    monkeypatch.setattr(
        cli,
        "_fetch_buildings",
        lambda *args: calls.append(("buildings", args)),
    )
    monkeypatch.setattr(cli, "_fetch_drains", lambda *args: calls.append(("drains", args)))
    aoi = tmp_path / "aoi.geojson"
    out_dir = tmp_path / "processed"
    aoi.write_text("{}", encoding="utf-8")

    dem_result = runner.invoke(
        app,
        ["fetch-dem", "--aoi", str(aoi), "--out-dir", str(out_dir)],
    )
    buildings_result = runner.invoke(
        app,
        ["fetch-buildings", "--aoi", str(aoi), "--out-dir", str(out_dir)],
    )
    drains_result = runner.invoke(
        app,
        [
            "fetch-drains",
            "--aoi",
            str(aoi),
            "--dem",
            str(tmp_path / "dem.tif"),
            "--out-dir",
            str(out_dir),
        ],
    )

    assert dem_result.exit_code == 0
    assert buildings_result.exit_code == 0
    assert drains_result.exit_code == 0
    assert [call[0] for call in calls] == ["dem", "buildings", "drains"]
    assert calls[0][1][0] == aoi
    assert calls[0][1][2] == out_dir
    assert calls[1][1] == (aoi, out_dir)
    assert calls[2][1] == (aoi, tmp_path / "dem.tif", out_dir)


def test_criticality_command_passes_dem_and_threshold(tmp_path, monkeypatch) -> None:
    from drainwatch_geo import cli

    calls = []
    monkeypatch.setattr(cli, "_compute_criticality", lambda *args: calls.append(args))
    paths = [tmp_path / name for name in ("drains.geojson", "buildings.geojson", "zones.geojson")]
    dem = tmp_path / "dem.tif"
    out_dir = tmp_path / "output"
    result = runner.invoke(
        app,
        [
            "criticality",
            "--drains",
            str(paths[0]),
            "--buildings",
            str(paths[1]),
            "--catchments",
            str(paths[2]),
            "--dem",
            str(dem),
            "--rel-elev-m",
            "1.5",
            "--out-dir",
            str(out_dir),
        ],
    )

    assert result.exit_code == 0
    assert calls == [(paths[0], paths[1], paths[2], dem, 1.5, out_dir)]
