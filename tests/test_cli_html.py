# -*- coding: utf-8 -*-
"""Smoke: HTML report generation for the C fixture."""
import os
from pathlib import Path

from xlizard.xlizard import main


def test_html_report_contains_cogc(all_metrics_c, tmp_path):
    out = tmp_path / "report.html"
    try:
        main([
            "xlizard",
            "--html",
            "-o", str(out),
            "-E", "cognitive",
            "-E", "nd",
            str(all_metrics_c),
        ])
    except SystemExit as exc:
        assert exc.code in (0, None) or int(exc.code or 0) == 0

    text = out.read_text(encoding="utf-8", errors="ignore")
    assert "CogC" in text
    assert "nested_if" in text
    assert "Суммарная оценка качества" in text
    assert "quality-score-value" in text
    assert "Длина (Length)" in text
    assert "Мягкое:" in text
    assert "Балл = 100" in text
    assert "quality_score" in text or "soft_func_weight" in text
    assert "table-scroll" in text
    assert "Сводка файла" in text
    assert "Logic" in text
    assert "Cond" in text
    # Default config has HIS off → note present, HIS column tooltips absent
    assert "HIS-метрики отключены" in text or "HIS откл" in text
    assert "Отключённые метрики" in text
    assert out.stat().st_size > 1000


def test_html_hides_disabled_optional_metrics(all_metrics_c, tmp_path, monkeypatch):
    from xlizard.thresholds import write_app_config

    monkeypatch.chdir(tmp_path)
    write_app_config(
        tmp_path / "xlizard.json",
        his_metrics=False,
        metric_enabled={
            "length": False,
            "max_nesting_depth": False,
            "logical_operators": False,
        },
    )
    out = tmp_path / "off.html"
    try:
        main([
            "xlizard",
            "--html",
            "-o", str(out),
            "-E", "cognitive",
            "-E", "nd",
            str(all_metrics_c),
        ])
    except SystemExit as exc:
        assert exc.code in (0, None) or int(exc.code or 0) == 0
    text = out.read_text(encoding="utf-8", errors="ignore")
    assert "Длина (Length)" not in text
    assert "Вложенность (ND)" not in text
    assert "Цикл. сложность (CCN)" in text
    assert "Отключённые метрики" in text
    assert "Когнитивная сложность" in text or "CogC" in text
