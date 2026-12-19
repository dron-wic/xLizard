# -*- coding: utf-8 -*-
import re
from pathlib import Path

import pytest

from xlizard.cli import APP_NAME, run
from xlizard.thresholds import write_app_config


def test_cli_version(capsys):
    assert run(["--version"]) == 0
    out = capsys.readouterr().out
    assert APP_NAME in out
    assert "1." in out


def test_cli_help_shows_paths(capsys):
    with pytest.raises(SystemExit) as exc:
        run(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "--input" in out
    assert "--output" in out
    assert "файл или папк" in out.lower() or "ПУТЬ" in out
    assert "xlizard.json" in out


def _sample_c() -> Path:
    src = Path(__file__).resolve().parent / "fixtures" / "c"
    candidates = sorted(src.glob("*.c"))
    if not candidates:
        pytest.skip("no C fixtures")
    return candidates[0]


def _stamped_report(folder: Path, stem: str, ext: str) -> Path:
    pattern = re.compile(r"^%s_\d{8}_\d{6}\.%s$" % (re.escape(stem), re.escape(ext)))
    matches = [path for path in folder.iterdir() if pattern.match(path.name)]
    assert len(matches) == 1, [path.name for path in folder.iterdir()]
    return matches[0]


def test_cli_html_report(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    sample = _sample_c()
    out_dir = tmp_path / "out"
    code = run(
        [
            "--input",
            str(sample),
            "--output",
            str(out_dir),
            "--threads",
            "1",
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    captured = capsys.readouterr()
    report = _stamped_report(out_dir, sample.stem, "html")
    assert "Настройки:" in captured.out
    assert "xlizard.json" in captured.out
    assert "Вход (файл/папка):" in captured.out
    assert "Папка отчёта:" in captured.out
    assert "Выход (отчёт):" in captured.out
    assert "Формат:             html" in captured.out
    assert code == 0
    assert report.is_file()
    text = report.read_text(encoding="utf-8", errors="ignore")
    assert "DOCTYPE" in text or "Отчёт" in text


def test_cli_default_output_beside_input(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    sample = tmp_path / "board.c"
    sample.write_bytes(_sample_c().read_bytes())
    code = run(
        [
            "--input",
            str(sample),
            "--threads",
            "1",
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    assert code == 0
    _stamped_report(tmp_path, "board", "html")


def test_cli_default_output_beside_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    folder = tmp_path / "drivers"
    folder.mkdir()
    (folder / "board.c").write_bytes(_sample_c().read_bytes())
    code = run(
        [
            "--input",
            str(folder),
            "--threads",
            "1",
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    assert code == 0
    _stamped_report(tmp_path, "drivers", "html")


def test_cli_format_xml(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    sample = tmp_path / "board.c"
    sample.write_bytes(_sample_c().read_bytes())
    out_dir = tmp_path / "xmlout"
    code = run(
        [
            "--input",
            str(sample),
            "--output",
            str(out_dir),
            "--format",
            "xml",
            "--threads",
            "1",
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    report = _stamped_report(out_dir, "board", "xml")
    assert code == 0
    assert report.is_file()
    assert "Формат:             xml" in capsys.readouterr().out


def test_cli_rejects_output_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    code = run(
        [
            "--input",
            str(_sample_c()),
            "--output",
            str(tmp_path / "report.html"),
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    assert code == 2
    assert "папк" in capsys.readouterr().err.lower()
