# -*- coding: utf-8 -*-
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


def test_cli_html_report(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_app_config(tmp_path / "xlizard.json", his_metrics=False)
    src = Path(__file__).resolve().parent / "fixtures" / "c"
    # pick a small known fixture if present, else skip
    candidates = list(src.glob("*.c"))
    if not candidates:
        pytest.skip("no C fixtures")
    sample = candidates[0]
    out = tmp_path / "out" / "report.html"
    code = run(
        [
            "--input",
            str(sample),
            "--output",
            str(out),
            "--threads",
            "1",
            "--config",
            str(tmp_path / "xlizard.json"),
        ]
    )
    captured = capsys.readouterr()
    assert "Настройки:" in captured.out
    assert "xlizard.json" in captured.out
    assert "Вход (файл/папка):" in captured.out
    assert "Выход (отчёт):" in captured.out
    assert code == 0
    assert out.is_file()
    text = out.read_text(encoding="utf-8", errors="ignore")
    assert "DOCTYPE" in text or "Отчёт" in text
