# -*- coding: utf-8 -*-
"""
Консольный фронтенд xLizard: явные параметры входа/выхода.
Настройки — из xlizard.json рядом с исполняемым файлом.
"""
from __future__ import annotations

import argparse
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

from xlizard.thresholds import (
    application_dir,
    config_path,
    load_app_config,
    sync_sourcemonitor_config,
)


APP_NAME = "xLizard-cli"
SUPPORTED_EXTS = (".c", ".h", ".cpp", ".hpp", ".cc", ".cxx", ".mm")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=(
            "Консольный анализ метрик сложности C/C++ (xLizard).\n"
            "Настройки (пороги, HIS, оценка качества) читаются из xlizard.json "
            "рядом с исполняемым файлом."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Примеры:\n"
            "  %(prog)s --input \"D:\\src\\board.c\"\n"
            "  %(prog)s -i \"D:\\src\\drivers\" -o \"D:\\out\" --format xml\n"
            "  %(prog)s -i board.c --threads 4\n"
            "\n"
            "Файл настроек по умолчанию:\n"
            "  <папка_exe>\\xlizard.json\n"
        ),
    )
    parser.add_argument(
        "--input",
        "-i",
        dest="input_path",
        required=True,
        metavar="ПУТЬ",
        help="Путь к файлу или папке с исходниками C/C++ (анализ)",
    )
    parser.add_argument(
        "--output",
        "-o",
        dest="output_path",
        default=None,
        metavar="ПАПКА",
        help=(
            "Папка для сохранения отчёта "
            "(по умолчанию — рядом с входным файлом или папкой). "
            "Имя файла: имя входа и дата-время создания"
        ),
    )
    parser.add_argument(
        "--format",
        "-f",
        dest="report_format",
        choices=("html", "xml"),
        default="html",
        metavar="ФОРМАТ",
        help="Формат отчёта: html или xml (по умолчанию html)",
    )
    parser.add_argument(
        "--threads",
        "-t",
        dest="threads",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        metavar="N",
        help="Число рабочих потоков (по умолчанию: половина CPU)",
    )
    parser.add_argument(
        "--config",
        "-c",
        dest="config_file",
        default=None,
        metavar="ПУТЬ",
        help="Путь к xlizard.json (по умолчанию — рядом с исполняемым файлом)",
    )
    parser.add_argument(
        "--open",
        dest="open_report",
        action="store_true",
        help="После успеха открыть HTML-отчёт в браузере",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Показать версию и выйти",
    )
    return parser


_REPORT_SUFFIXES = (".html", ".htm", ".xml")


def _report_stem(input_path: Path) -> str:
    if input_path.is_dir():
        return input_path.name or "xlizard_report"
    return input_path.stem or "xlizard_report"


def _output_directory(raw: str | None) -> Path | None:
    """Return the report folder, or None to use the default next to the input."""
    if not raw:
        return None
    path = Path(raw).expanduser().resolve()
    if path.suffix.lower() in _REPORT_SUFFIXES:
        raise ValueError(
            "--output должен быть папкой, а не файлом отчёта. "
            "Формат задаётся параметром --format (html или xml)."
        )
    if path.exists() and not path.is_dir():
        raise ValueError("--output должен быть папкой: %s" % path)
    return path


def _report_stamp(now: datetime | None = None) -> str:
    return (now or datetime.now()).strftime("%Y%m%d_%H%M%S")


def _report_path(input_path: Path, output_dir: Path | None, report_format: str) -> Path:
    folder = output_dir if output_dir is not None else input_path.parent
    ext = ".xml" if report_format == "xml" else ".html"
    name = "%s_%s%s" % (_report_stem(input_path), _report_stamp(), ext)
    return folder / name


def _validate_paths(input_path: Path, output_dir: Path) -> None:
    if not input_path.exists():
        raise FileNotFoundError("Входной путь не найден: %s" % input_path)
    if input_path.is_file() and input_path.suffix.lower() not in SUPPORTED_EXTS:
        print(
            "Предупреждение: расширение %s не из типичных C/C++ %s"
            % (input_path.suffix, ", ".join(SUPPORTED_EXTS)),
            file=sys.stderr,
        )
    output_dir.mkdir(parents=True, exist_ok=True)


def _build_xlizard_argv(
    *,
    input_path: Path,
    output_path: Path,
    report_format: str,
    threads: int,
    thresholds: dict,
) -> list[str]:
    argv = [
        APP_NAME,
        "--html" if report_format == "html" else "--xml",
        "-o",
        str(output_path),
        "-t",
        str(max(1, threads)),
        "-C",
        str(int(thresholds["cyclomatic_complexity"])),
        "-E",
        "cognitive",
        "--CogC",
        str(int(thresholds["cognitive_complexity"])),
        "-E",
        "nd",
        "-N",
        str(int(thresholds["max_nesting_depth"])),
    ]
    for key in (
        "cyclomatic_complexity",
        "cognitive_complexity",
        "max_nesting_depth",
        "nloc",
        "token_count",
        "parameter_count",
        "length",
    ):
        argv.extend(["-T", "%s=%s" % (key, int(thresholds[key]))])
    argv.append(str(input_path))
    return argv


def run(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    # Allow --version without required --input/--output
    if argv is None:
        argv = sys.argv[1:]
    if any(a in ("--version",) for a in argv):
        try:
            from xlizard import __version__ as pkg_version
        except Exception:
            pkg_version = "?"
        print("%s %s" % (APP_NAME, pkg_version))
        return 0

    args = parser.parse_args(argv)

    try:
        from xlizard import __version__ as pkg_version
    except Exception:
        pkg_version = "?"

    input_path = Path(args.input_path).expanduser().resolve()
    report_format = args.report_format or "html"
    try:
        output_dir = _output_directory(args.output_path)
    except ValueError as exc:
        print("Ошибка: %s" % exc, file=sys.stderr)
        return 2
    output_path = _report_path(input_path, output_dir, report_format)

    cfg_file = config_path(args.config_file)

    print("%s %s" % (APP_NAME, pkg_version))
    print("Исполняемый каталог: %s" % application_dir())
    print("Настройки:          %s" % cfg_file)
    print("Вход (файл/папка):  %s" % input_path)
    print("Папка отчёта:       %s" % output_path.parent)
    print("Выход (отчёт):      %s" % output_path)
    print("Формат:             %s" % report_format)
    print("Потоки:             %s" % max(1, int(args.threads)))
    print("")

    try:
        _validate_paths(input_path, output_path.parent)
    except (OSError, FileNotFoundError) as exc:
        print("Ошибка: %s" % exc, file=sys.stderr)
        return 2

    try:
        app_cfg = load_app_config(str(cfg_file), create_if_missing=True)
    except Exception as exc:
        print("Ошибка чтения настроек %s: %s" % (cfg_file, exc), file=sys.stderr)
        return 2

    thresholds = dict(app_cfg["thresholds"])
    sync_sourcemonitor_config(thresholds)
    his = bool(app_cfg.get("his_metrics", False))
    print("HIS-метрики:        %s" % ("вкл." if his else "выкл."))
    print("Запуск анализа…\n")

    from xlizard.xlizard import main as xlizard_main

    xlizard_argv = _build_xlizard_argv(
        input_path=input_path,
        output_path=output_path,
        report_format=report_format,
        threads=int(args.threads),
        thresholds=thresholds,
    )

    # Point config loader at the same JSON (xlizard.main uses load_app_config())
    old_cwd = Path.cwd()
    prev_cfg_env = os.environ.get("XLIZARD_CONFIG")
    os.environ["XLIZARD_CONFIG"] = str(cfg_file)
    exit_code = 0
    try:
        # Prefer exe dir so relative lookups stay with the portable layout
        if getattr(sys, "frozen", False):
            os.chdir(application_dir())
        try:
            xlizard_main(xlizard_argv)
        except SystemExit as exc:
            if exc.code is None:
                exit_code = 0
            elif isinstance(exc.code, int):
                exit_code = exc.code
            else:
                exit_code = 1
        except Exception:
            print(traceback.format_exc(), file=sys.stderr)
            return 2
    finally:
        if prev_cfg_env is None:
            os.environ.pop("XLIZARD_CONFIG", None)
        else:
            os.environ["XLIZARD_CONFIG"] = prev_cfg_env
        try:
            os.chdir(old_cwd)
        except OSError:
            pass

    if output_path.is_file():
        print("\nГотово. Отчёт: %s" % output_path)
        if args.open_report and report_format == "html":
            try:
                import webbrowser

                webbrowser.open(output_path.as_uri())
            except Exception as exc:
                print("Не удалось открыть браузер: %s" % exc, file=sys.stderr)
        return 0 if exit_code == 0 else exit_code

    print(
        "\nАнализ завершён (код %s), но файл отчёта не найден: %s"
        % (exit_code, output_path),
        file=sys.stderr,
    )
    return exit_code or 1


def main(argv: list[str] | None = None) -> None:
    raise SystemExit(run(argv))


if __name__ == "__main__":
    main()
