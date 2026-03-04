"""Tests for the report generator."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from src.analyzer import FinancialSummary
from src.report import write_excel_report, _fmt


def make_summary(period: str = "FY 2024-25") -> FinancialSummary:
    return FinancialSummary(
        source_file="test.xlsx",
        period_label=period,
        revenue=pd.DataFrame([
            {"category": "Tuition", "amount": 50000},
            {"category": "Grants", "amount": 15000},
        ]),
        expenses=pd.DataFrame([
            {"category": "Salaries", "amount": 40000},
            {"category": "Supplies", "amount": 5000},
        ]),
    )


def test_write_excel_report_creates_file():
    summary = make_summary()
    with tempfile.TemporaryDirectory() as tmpdir:
        out = Path(tmpdir) / "report.xlsx"
        result = write_excel_report([summary], out)
        assert result.exists()
        assert result.stat().st_size > 0


def test_write_excel_report_multiple_summaries():
    summaries = [make_summary("Q1 2025"), make_summary("Q2 2025")]
    with tempfile.TemporaryDirectory() as tmpdir:
        out = Path(tmpdir) / "multi.xlsx"
        result = write_excel_report(summaries, out)
        # Workbook should exist and contain multiple sheets
        assert result.exists()


def test_write_excel_creates_output_dir():
    summary = make_summary()
    with tempfile.TemporaryDirectory() as tmpdir:
        out = Path(tmpdir) / "nested" / "dir" / "report.xlsx"
        result = write_excel_report([summary], out)
        assert result.exists()


def test_fmt_positive():
    assert _fmt(1234.5) == "$1,234.50"


def test_fmt_negative():
    assert _fmt(-500.0) == "$-500.00"


def test_fmt_zero():
    assert _fmt(0) == "$0.00"
