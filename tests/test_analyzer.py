"""Tests for EdlioAnalyzer and FinancialSummary."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import patch, MagicMock

import pandas as pd
import pytest

from src.analyzer import EdlioAnalyzer, FinancialSummary


# ---------------------------------------------------------------------------
# FinancialSummary unit tests
# ---------------------------------------------------------------------------

def make_summary(revenue_rows=None, expense_rows=None) -> FinancialSummary:
    revenue = pd.DataFrame(revenue_rows or [], columns=["category", "amount"])
    expenses = pd.DataFrame(expense_rows or [], columns=["category", "amount"])
    return FinancialSummary(
        source_file="test.xlsx",
        period_label="FY 2024-25",
        revenue=revenue,
        expenses=expenses,
    )


def test_total_revenue():
    s = make_summary(revenue_rows=[
        {"category": "Tuition", "amount": 10000},
        {"category": "Grants", "amount": 5000},
    ])
    assert s.total_revenue == 15000.0


def test_total_expenses():
    s = make_summary(expense_rows=[
        {"category": "Salaries", "amount": 8000},
        {"category": "Supplies", "amount": 2000},
    ])
    assert s.total_expenses == 10000.0


def test_net_income_positive():
    s = make_summary(
        revenue_rows=[{"category": "Revenue A", "amount": 20000}],
        expense_rows=[{"category": "Expense A", "amount": 12000}],
    )
    assert s.net_income == 8000.0


def test_net_income_negative():
    s = make_summary(
        revenue_rows=[{"category": "Revenue A", "amount": 5000}],
        expense_rows=[{"category": "Expense A", "amount": 9000}],
    )
    assert s.net_income == -4000.0


def test_empty_summary():
    s = make_summary()
    assert s.total_revenue == 0.0
    assert s.total_expenses == 0.0
    assert s.net_income == 0.0


def test_as_pl_table_contains_net_income():
    s = make_summary(
        revenue_rows=[{"category": "Fees", "amount": 1000}],
        expense_rows=[{"category": "Rent", "amount": 600}],
    )
    pl = s.as_pl_table()
    net_rows = pl[pl["section"] == "NET INCOME"]
    assert len(net_rows) == 1
    assert net_rows.iloc[0]["amount"] == pytest.approx(400.0)


# ---------------------------------------------------------------------------
# EdlioAnalyzer._classify_section
# ---------------------------------------------------------------------------

def test_classify_section_revenue():
    analyzer = EdlioAnalyzer()
    assert analyzer._classify_section("Total Revenue") == "revenue"
    assert analyzer._classify_section("Grant income") == "revenue"


def test_classify_section_expense():
    analyzer = EdlioAnalyzer()
    assert analyzer._classify_section("Salary and benefits") == "expense"
    assert analyzer._classify_section("Operating Costs") == "expense"


def test_classify_section_unknown():
    analyzer = EdlioAnalyzer()
    assert analyzer._classify_section("Miscellaneous") is None


# ---------------------------------------------------------------------------
# EdlioAnalyzer._is_numeric / _to_float
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value,expected", [
    ("1234.56", True),
    ("$1,234.56", True),
    ("1,000", True),
    ("abc", False),
    (None, False),
    ("", False),
])
def test_is_numeric(value, expected):
    assert EdlioAnalyzer._is_numeric(value) == expected


@pytest.mark.parametrize("value,expected", [
    ("1234.56", 1234.56),
    ("$1,234.56", 1234.56),
    ("1,000", 1000.0),
    ("abc", None),
])
def test_to_float(value, expected):
    result = EdlioAnalyzer._to_float(value)
    if expected is None:
        assert result is None
    else:
        assert result == pytest.approx(expected)


# ---------------------------------------------------------------------------
# EdlioAnalyzer.analyze — file not found
# ---------------------------------------------------------------------------

def test_analyze_file_not_found():
    analyzer = EdlioAnalyzer()
    with pytest.raises(FileNotFoundError):
        analyzer.analyze("/nonexistent/path/file.xlsx")


# ---------------------------------------------------------------------------
# EdlioAnalyzer._parse_sheet — synthetic DataFrames
# ---------------------------------------------------------------------------

def make_sheet_df(rows: list[list]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_parse_sheet_basic():
    """A simple sheet with a Revenue section header and two line items."""
    analyzer = EdlioAnalyzer()
    df = make_sheet_df([
        ["Category", None, "Amount"],
        ["Revenue", None, None],
        ["Tuition Fees", None, 12000],
        ["Government Grant", None, 3000],
        ["Total Revenue", None, 15000],
        ["Expenses", None, None],
        ["Teacher Salaries", None, 8000],
        ["Utilities", None, 2000],
        ["Total Expenses", None, 10000],
    ])
    revenue, expenses = analyzer._parse_sheet(df, "Sheet1")
    assert len(revenue) == 2
    assert len(expenses) == 2
    assert any(r["category"] == "Tuition Fees" for r in revenue)
    assert any(e["category"] == "Teacher Salaries" for e in expenses)


def test_parse_sheet_skips_totals():
    analyzer = EdlioAnalyzer()
    df = make_sheet_df([
        ["Category", None, "Amount"],
        ["Revenue", None, None],
        ["Fee Income", None, 5000],
        ["Total Revenue", None, 5000],
    ])
    revenue, _ = analyzer._parse_sheet(df, "Sheet1")
    categories = [r["category"] for r in revenue]
    assert "Total Revenue" not in categories
    assert "Fee Income" in categories


def test_parse_sheet_empty():
    analyzer = EdlioAnalyzer()
    df = pd.DataFrame()
    revenue, expenses = analyzer._parse_sheet(df, "EmptySheet")
    assert revenue == []
    assert expenses == []
