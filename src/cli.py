"""
CLI entry point for kathy-finance Edlio analyzer.

Usage examples:
    python -m src.cli analyze report.xlsx
    python -m src.cli analyze report.xlsx --output output/report.xlsx --period "FY 2024-25"
    python -m src.cli analyze *.xlsx --output output/combined.xlsx
"""

from __future__ import annotations

import sys
from pathlib import Path

import click

from .analyzer import EdlioAnalyzer
from .report import print_console_report, write_excel_report


@click.group()
def cli():
    """kathy-finance: Edlio financial data analyzer and report generator."""


@cli.command()
@click.argument("files", nargs=-1, required=True, type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    default=None,
    help="Output Excel report path (default: output/<first_filename>_report.xlsx).",
)
@click.option(
    "--period", "-p",
    default=None,
    help="Period label, e.g. 'FY 2024-25'. Inferred from filename if omitted.",
)
@click.option(
    "--no-excel",
    is_flag=True,
    default=False,
    help="Skip Excel output; print to console only.",
)
def analyze(files: tuple[str, ...], output: str | None, period: str | None, no_excel: bool):
    """
    Analyze one or more Edlio Excel files and generate a financial report.

    FILES: one or more .xlsx paths exported from Edlio.
    """
    analyzer = EdlioAnalyzer()
    summaries = []

    for filepath in files:
        path = Path(filepath)
        period_label = period or path.stem.replace("_", " ").replace("-", " ")

        click.echo(f"Analyzing: {path.name} ...")
        try:
            summary = analyzer.analyze(path, period_label=period_label)
        except Exception as exc:
            click.secho(f"  ERROR: {exc}", fg="red", err=True)
            sys.exit(1)

        summaries.append(summary)
        print_console_report(summary)

    if not no_excel and summaries:
        if output is None:
            first_stem = Path(files[0]).stem
            output = f"output/{first_stem}_report.xlsx"

        out_path = write_excel_report(summaries, output)
        click.secho(f"\nExcel report saved: {out_path}", fg="green")


def main():
    cli()


if __name__ == "__main__":
    main()
