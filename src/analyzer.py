"""
Edlio financial Excel analyzer.

Reads Edlio-exported Excel workbooks and produces structured revenue/expense
summary DataFrames ready for report generation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class FinancialSummary:
    """Holds the parsed revenue and expense data for one Edlio file."""

    source_file: str
    period_label: str

    revenue: pd.DataFrame = field(default_factory=pd.DataFrame)
    expenses: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def total_revenue(self) -> float:
        return float(self.revenue["amount"].sum()) if not self.revenue.empty else 0.0

    @property
    def total_expenses(self) -> float:
        return float(self.expenses["amount"].sum()) if not self.expenses.empty else 0.0

    @property
    def net_income(self) -> float:
        return self.total_revenue - self.total_expenses

    def as_pl_table(self) -> pd.DataFrame:
        """Return a combined P&L table with section labels."""
        rows = []

        if not self.revenue.empty:
            rows.append({"section": "REVENUE", "category": "", "amount": None})
            for _, row in self.revenue.iterrows():
                rows.append({"section": "REVENUE", "category": row["category"], "amount": row["amount"]})
            rows.append({"section": "REVENUE", "category": "Total Revenue", "amount": self.total_revenue})

        rows.append({"section": "", "category": "", "amount": None})  # blank separator

        if not self.expenses.empty:
            rows.append({"section": "EXPENSES", "category": "", "amount": None})
            for _, row in self.expenses.iterrows():
                rows.append({"section": "EXPENSES", "category": row["category"], "amount": row["amount"]})
            rows.append({"section": "EXPENSES", "category": "Total Expenses", "amount": self.total_expenses})

        rows.append({"section": "", "category": "", "amount": None})
        rows.append({"section": "NET INCOME", "category": "", "amount": self.net_income})

        return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Loader / parser
# ---------------------------------------------------------------------------

class EdlioAnalyzer:
    """
    Parses Edlio financial Excel exports.

    Expected sheet structure (flexible):
    - One or more sheets containing rows of financial line items.
    - Each row has at minimum: a description/category column and a numeric amount column.
    - Rows are classified as Revenue or Expense based on a configurable section
      header or category keyword list.

    If the workbook uses a different layout, subclass and override `_parse_sheet`.
    """

    REVENUE_KEYWORDS = {"revenue", "income", "receipts", "proceeds", "grant", "donation", "fee"}
    EXPENSE_KEYWORDS = {"expense", "expenditure", "cost", "disbursement", "payroll", "salary", "purchase"}

    def __init__(
        self,
        revenue_keywords: set[str] | None = None,
        expense_keywords: set[str] | None = None,
    ):
        if revenue_keywords:
            self.REVENUE_KEYWORDS = revenue_keywords
        if expense_keywords:
            self.EXPENSE_KEYWORDS = expense_keywords

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self, filepath: str | Path, period_label: str = "") -> FinancialSummary:
        """
        Load an Edlio Excel file and return a FinancialSummary.

        Parameters
        ----------
        filepath:
            Path to the .xlsx file.
        period_label:
            Human-readable label for the period (e.g. "FY 2024-25").
            Inferred from the filename if not supplied.
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if not period_label:
            period_label = path.stem.replace("_", " ").replace("-", " ")

        xl = pd.ExcelFile(path, engine="openpyxl")
        revenue_rows: list[dict] = []
        expense_rows: list[dict] = []

        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name, header=None)
            sheet_revenue, sheet_expenses = self._parse_sheet(df, sheet_name)
            revenue_rows.extend(sheet_revenue)
            expense_rows.extend(sheet_expenses)

        revenue_df = pd.DataFrame(revenue_rows, columns=["category", "amount"]) if revenue_rows else pd.DataFrame(columns=["category", "amount"])
        expenses_df = pd.DataFrame(expense_rows, columns=["category", "amount"]) if expense_rows else pd.DataFrame(columns=["category", "amount"])

        return FinancialSummary(
            source_file=str(path),
            period_label=period_label,
            revenue=revenue_df,
            expenses=expenses_df,
        )

    # ------------------------------------------------------------------
    # Internal parsing
    # ------------------------------------------------------------------

    def _parse_sheet(self, df: pd.DataFrame, sheet_name: str) -> tuple[list[dict], list[dict]]:
        """
        Scan a raw sheet DataFrame and classify rows as revenue or expenses.

        Strategy:
        1. Look for a header row that contains a description column and at least
           one numeric column.
        2. Walk rows; when a section header is found, set the current section.
        3. Classify rows by section header first, then by keyword matching.
        """
        revenue: list[dict] = []
        expenses: list[dict] = []

        # Find header row: a row where most cells are non-numeric strings
        header_row_idx, desc_col, amount_col = self._detect_layout(df)
        if desc_col is None or amount_col is None:
            return revenue, expenses

        data = df.iloc[header_row_idx + 1 :].reset_index(drop=True)
        current_section: str | None = None

        for _, row in data.iterrows():
            desc_val = row.iloc[desc_col]
            amt_val = row.iloc[amount_col]

            # Skip fully empty rows
            if pd.isna(desc_val) and pd.isna(amt_val):
                continue

            desc_str = str(desc_val).strip() if not pd.isna(desc_val) else ""

            # Detect section header (non-numeric, bold-ish, no amount)
            if pd.isna(amt_val) or not self._is_numeric(amt_val):
                section_guess = self._classify_section(desc_str)
                if section_guess:
                    current_section = section_guess
                continue

            amount = self._to_float(amt_val)
            if amount is None or desc_str == "":
                continue

            # Skip subtotals / totals rows
            if any(kw in desc_str.lower() for kw in ("total", "subtotal", "net")):
                continue

            section = current_section or self._classify_section(desc_str)

            if section == "revenue":
                revenue.append({"category": desc_str, "amount": amount})
            elif section == "expense":
                expenses.append({"category": desc_str, "amount": amount})

        return revenue, expenses

    def _detect_layout(self, df: pd.DataFrame) -> tuple[int, int | None, int | None]:
        """Return (header_row_index, description_col_index, amount_col_index)."""
        for row_idx in range(min(20, len(df))):
            row = df.iloc[row_idx]
            str_cols = [i for i, v in enumerate(row) if isinstance(v, str) and v.strip()]
            num_cols = [
                i for i, v in enumerate(row)
                if isinstance(v, str) and any(kw in v.lower() for kw in ("amount", "total", "budget", "actual", "balance"))
            ]
            if str_cols:
                desc_col = str_cols[0]
                # Look for amount column in subsequent columns
                if num_cols:
                    amount_col = num_cols[-1]
                else:
                    # Fall back: first column with numeric data in the next rows
                    amount_col = self._find_numeric_col(df, row_idx + 1, start_after=desc_col)
                if amount_col is not None:
                    return row_idx, desc_col, amount_col

        # No clear header found — try row 0 with first col as desc, last numeric as amount
        amount_col = self._find_numeric_col(df, 0, start_after=0)
        return 0, 0, amount_col

    def _find_numeric_col(self, df: pd.DataFrame, start_row: int, start_after: int) -> int | None:
        """Find the rightmost column that contains numeric values after start_after."""
        sample = df.iloc[start_row: start_row + 10]
        for col_idx in range(df.shape[1] - 1, start_after, -1):
            col = sample.iloc[:, col_idx]
            if col.apply(lambda v: self._is_numeric(v)).sum() >= 2:
                return col_idx
        return None

    def _classify_section(self, text: str) -> str | None:
        lower = text.lower()
        if any(kw in lower for kw in self.REVENUE_KEYWORDS):
            return "revenue"
        if any(kw in lower for kw in self.EXPENSE_KEYWORDS):
            return "expense"
        return None

    @staticmethod
    def _is_numeric(value) -> bool:
        try:
            float(str(value).replace(",", "").replace("$", "").strip())
            return True
        except (ValueError, TypeError):
            return False

    @staticmethod
    def _to_float(value) -> float | None:
        try:
            return float(str(value).replace(",", "").replace("$", "").strip())
        except (ValueError, TypeError):
            return None
