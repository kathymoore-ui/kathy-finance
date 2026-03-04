"""
Financial report generator.

Takes a FinancialSummary (or list of them) and writes:
  - An Excel workbook with a P&L summary sheet and a data sheet
  - A console-friendly rich table (optional)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .analyzer import FinancialSummary


# ---------------------------------------------------------------------------
# Excel report
# ---------------------------------------------------------------------------

def write_excel_report(
    summaries: list[FinancialSummary],
    output_path: str | Path,
) -> Path:
    """
    Write one or more FinancialSummary objects to an Excel workbook.

    Each summary gets its own P&L sheet named after its period label.
    A combined overview sheet is added when multiple summaries are provided.

    Returns the resolved output path.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine="xlsxwriter") as writer:
        workbook = writer.book
        _define_formats(workbook)

        for summary in summaries:
            _write_pl_sheet(writer, workbook, summary)

        if len(summaries) > 1:
            _write_overview_sheet(writer, workbook, summaries)

    return output_path


# ---------------------------------------------------------------------------
# Console report (uses rich if available, falls back to plain text)
# ---------------------------------------------------------------------------

def print_console_report(summary: FinancialSummary) -> None:
    """Print a formatted P&L summary to the console."""
    try:
        from rich.console import Console
        from rich.table import Table
        from rich import box

        console = Console()
        table = Table(
            title=f"Financial Summary — {summary.period_label}",
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("Section", style="bold", width=14)
        table.add_column("Category", width=40)
        table.add_column("Amount", justify="right", width=16)

        _add_section_to_rich_table(table, "REVENUE", summary.revenue, summary.total_revenue)
        table.add_row("", "", "")
        _add_section_to_rich_table(table, "EXPENSES", summary.expenses, summary.total_expenses)
        table.add_row("", "", "")

        net_style = "green" if summary.net_income >= 0 else "red"
        table.add_row(
            "[bold]NET INCOME[/bold]",
            "",
            f"[{net_style}][bold]{_fmt(summary.net_income)}[/bold][/{net_style}]",
        )

        console.print(table)

    except ImportError:
        _print_plain_report(summary)


# ---------------------------------------------------------------------------
# Internal helpers — Excel formatting
# ---------------------------------------------------------------------------

_FORMATS: dict = {}


def _define_formats(workbook) -> None:
    _FORMATS["title"] = workbook.add_format({
        "bold": True, "font_size": 14, "font_color": "#1F3864",
    })
    _FORMATS["section_header"] = workbook.add_format({
        "bold": True, "font_color": "#FFFFFF", "bg_color": "#1F3864",
        "border": 1,
    })
    _FORMATS["label"] = workbook.add_format({"indent": 1})
    _FORMATS["amount"] = workbook.add_format({"num_format": "#,##0.00", "indent": 1})
    _FORMATS["total"] = workbook.add_format({
        "bold": True, "num_format": "#,##0.00",
        "top": 1, "bottom": 2,
    })
    _FORMATS["net_pos"] = workbook.add_format({
        "bold": True, "num_format": "#,##0.00",
        "font_color": "#006100", "bg_color": "#C6EFCE",
        "top": 1, "bottom": 2,
    })
    _FORMATS["net_neg"] = workbook.add_format({
        "bold": True, "num_format": "#,##0.00",
        "font_color": "#9C0006", "bg_color": "#FFC7CE",
        "top": 1, "bottom": 2,
    })


def _write_pl_sheet(writer, workbook, summary: FinancialSummary) -> None:
    sheet_name = summary.period_label[:31]  # Excel limit
    worksheet = workbook.add_worksheet(sheet_name)
    writer.sheets[sheet_name] = worksheet

    worksheet.set_column("A:A", 16)
    worksheet.set_column("B:B", 42)
    worksheet.set_column("C:C", 18)

    row = 0
    worksheet.write(row, 0, f"Financial Report — {summary.period_label}", _FORMATS["title"])
    worksheet.write(row, 1, f"Source: {Path(summary.source_file).name}")
    row += 2

    # Revenue section
    row = _write_section(worksheet, row, "REVENUE", summary.revenue, summary.total_revenue)
    row += 1

    # Expenses section
    row = _write_section(worksheet, row, "EXPENSES", summary.expenses, summary.total_expenses)
    row += 1

    # Net income
    net_fmt = _FORMATS["net_pos"] if summary.net_income >= 0 else _FORMATS["net_neg"]
    worksheet.write(row, 1, "NET INCOME", _FORMATS["total"])
    worksheet.write(row, 2, summary.net_income, net_fmt)


def _write_section(worksheet, start_row: int, title: str, df: pd.DataFrame, total: float) -> int:
    row = start_row
    worksheet.merge_range(row, 0, row, 2, title, _FORMATS["section_header"])
    row += 1

    if df.empty:
        worksheet.write(row, 1, "(no data)", _FORMATS["label"])
        row += 1
    else:
        for _, data_row in df.iterrows():
            worksheet.write(row, 1, data_row["category"], _FORMATS["label"])
            worksheet.write(row, 2, data_row["amount"], _FORMATS["amount"])
            row += 1

    worksheet.write(row, 1, f"Total {title.title()}", _FORMATS["total"])
    worksheet.write(row, 2, total, _FORMATS["total"])
    row += 1
    return row


def _write_overview_sheet(writer, workbook, summaries: list[FinancialSummary]) -> None:
    sheet_name = "Overview"
    worksheet = workbook.add_worksheet(sheet_name)
    writer.sheets[sheet_name] = worksheet

    worksheet.set_column("A:A", 28)
    for col in range(1, len(summaries) + 1):
        worksheet.set_column(col, col, 18)

    # Header row
    worksheet.write(0, 0, "Period", _FORMATS["section_header"])
    for col, summary in enumerate(summaries, start=1):
        worksheet.write(0, col, summary.period_label, _FORMATS["section_header"])

    row = 1
    for label, attr in [
        ("Total Revenue", "total_revenue"),
        ("Total Expenses", "total_expenses"),
        ("Net Income", "net_income"),
    ]:
        worksheet.write(row, 0, label, _FORMATS["total"])
        for col, summary in enumerate(summaries, start=1):
            value = getattr(summary, attr)
            fmt = (
                _FORMATS["net_pos"] if (attr == "net_income" and value >= 0)
                else _FORMATS["net_neg"] if (attr == "net_income" and value < 0)
                else _FORMATS["total"]
            )
            worksheet.write(row, col, value, fmt)
        row += 1


# ---------------------------------------------------------------------------
# Internal helpers — console
# ---------------------------------------------------------------------------

def _add_section_to_rich_table(table, section_label: str, df: pd.DataFrame, total: float) -> None:
    table.add_row(f"[bold]{section_label}[/bold]", "", "")
    if df.empty:
        table.add_row("", "[dim](no data)[/dim]", "")
    else:
        for _, row in df.iterrows():
            table.add_row("", row["category"], _fmt(row["amount"]))
    table.add_row("", f"[bold]Total {section_label.title()}[/bold]", f"[bold]{_fmt(total)}[/bold]")


def _print_plain_report(summary: FinancialSummary) -> None:
    width = 60
    print("=" * width)
    print(f" Financial Summary — {summary.period_label}")
    print(f" Source: {Path(summary.source_file).name}")
    print("=" * width)

    _print_plain_section("REVENUE", summary.revenue, summary.total_revenue)
    print()
    _print_plain_section("EXPENSES", summary.expenses, summary.total_expenses)
    print()
    print("-" * width)
    label = "NET INCOME"
    value = _fmt(summary.net_income)
    print(f"  {label:<40} {value:>14}")
    print("=" * width)


def _print_plain_section(title: str, df: pd.DataFrame, total: float) -> None:
    print(f"  {title}")
    print("  " + "-" * 56)
    if df.empty:
        print("    (no data)")
    else:
        for _, row in df.iterrows():
            print(f"    {row['category']:<38} {_fmt(row['amount']):>12}")
    print("  " + "-" * 56)
    print(f"    {'Total ' + title.title():<38} {_fmt(total):>12}")


def _fmt(value: float) -> str:
    return f"${value:,.2f}"
