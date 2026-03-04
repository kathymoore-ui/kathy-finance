# kathy-finance

A Python tool for analyzing Edlio financial exports and generating revenue & expense summary reports.

## Features

- Parses Edlio-exported Excel (`.xlsx`) workbooks
- Classifies line items as **Revenue** or **Expenses** automatically
- Generates formatted **Excel reports** with P&L sheets and an overview tab (when analyzing multiple periods)
- Prints a **console summary** table using `rich`
- Handles single-period and multi-period comparison reports

## Setup

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and adjust paths if needed:

```bash
cp .env.example .env
```

## Usage

### Analyze a single file

```bash
python -m src.cli analyze data/edlio_export.xlsx
```

### Specify a period label and output path

```bash
python -m src.cli analyze data/edlio_fy2025.xlsx \
    --period "FY 2024-25" \
    --output output/fy2025_report.xlsx
```

### Analyze multiple files (generates a comparison overview sheet)

```bash
python -m src.cli analyze data/q1.xlsx data/q2.xlsx data/q3.xlsx \
    --output output/combined_report.xlsx
```

### Console-only output (no Excel file)

```bash
python -m src.cli analyze data/edlio_export.xlsx --no-excel
```

## Project Structure

```
kathy-finance/
├── src/
│   ├── analyzer.py   # Edlio Excel parser & data model
│   ├── report.py     # Excel & console report generator
│   └── cli.py        # Command-line interface
├── tests/
│   ├── test_analyzer.py
│   └── test_report.py
├── data/             # Place Edlio .xlsx exports here (gitignored)
├── output/           # Generated reports land here (gitignored)
├── requirements.txt
├── .env.example
└── CLAUDE.md
```

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

## Customizing Keyword Detection

By default, rows are classified using built-in keyword lists. You can override them:

```python
from src.analyzer import EdlioAnalyzer

analyzer = EdlioAnalyzer(
    revenue_keywords={"revenue", "income", "donation", "grant"},
    expense_keywords={"expense", "salary", "payroll", "purchase"},
)
summary = analyzer.analyze("data/my_export.xlsx", period_label="FY 2024-25")
```
