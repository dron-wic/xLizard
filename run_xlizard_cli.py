# -*- coding: utf-8 -*-
"""Entry point for PyInstaller console build (xLizard-cli.exe)."""
import multiprocessing
import sys


def main():
    multiprocessing.freeze_support()
    from xlizard.cli import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
