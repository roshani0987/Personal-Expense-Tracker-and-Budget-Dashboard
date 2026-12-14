"""Report generation and Power BI dataset export helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Dict
import pandas as pd

from backend.analytics import calculate_kpis, get_category_breakdown
from backend.category_manager import STANDARD_CATEGORIES


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    
    """Convert any DataFrame to UTF-8 CSV bytes suitable for Streamlit download."""
    export_df = df.copy()
    for col in export_df.columns:
        if pd.api.types.is_datetime64_any_dtype(export_df[col]):
            export_df[col] = export_df[col].dt.strftime("%Y-%m-%d")
    return export_df.to_csv(index=False).encode("utf-8")


def generate_monthly_summary_report(
    expenses_df: pd.DataFrame,
    income_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    target_month: str,
) -> pd.DataFrame:
    """Build a structured monthly financial summary DataFrame for CSV export or display."""
    kpis = calculate_kpis(expenses_df, income_df, budgets_df, target_month=target_month)
    cat_df = get_category_breakdown(expenses_df, target_month=target_month)

    summary_rows = [
        {"Section": "Monthly Overview", "Metric": "Report Month", "Value": target_month},
        {"Section": "Monthly Overview", "Metric": "Total Income", "Value": kpis["total_income"]},
        {"Section": "Monthly Overview", "Metric": "Gross Expenses", "Value": kpis["gross_expenses"]},
        {"Section": "Monthly Overview", "Metric": "Total Refunds", "Value": kpis["total_refunds"]},
        {"Section": "Monthly Overview", "Metric": "Net Expenses", "Value": kpis["total_expenses"]},
        {"Section": "Monthly Overview", "Metric": "Remaining Balance", "Value": kpis["remaining_balance"]},
        {"Section": "Monthly Overview", "Metric": "Monthly Budget Limit", "Value": kpis["monthly_budget"]},
        {"Section": "Monthly Overview", "Metric": "Budget Utilization (%)", "Value": kpis["budget_utilization_pct"]},
        {"Section": "Monthly Overview", "Metric": "Transaction Count", "Value": kpis["transaction_count"]},
    ]

    for _, row in cat_df.iterrows():
        summary_rows.append(
            {
                "Section": "Category Breakdown",
                "Metric": f"{row['category']} (Net Spent)",
                "Value": float(row["net_spent"]),
            }
        )

    return pd.DataFrame(summary_rows)


def export_powerbi_datasets(
    expenses_df: pd.DataFrame,
    income_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    output_dir: Path,
) -> Dict[str, Path]:
    """Export star-schema CSV files ready for Microsoft Power BI ingestion."""
    output_dir.mkdir(parents=True, exist_ok=True)

    dim_categories = pd.DataFrame(
        [{"category_id": idx + 1, "category_name": name} for idx, name in enumerate(STANDARD_CATEGORIES)]
    )
    cat_map = dict(zip(dim_categories["category_name"], dim_categories["category_id"]))

    fact_expenses = expenses_df.copy()
    if not fact_expenses.empty:
        fact_expenses["category_id"] = fact_expenses["category"].map(cat_map).fillna(8).astype(int)
        fact_expenses["expense_date"] = pd.to_datetime(fact_expenses["expense_date"]).dt.strftime("%Y-%m-%d")

    fact_income = income_df.copy()
    if not fact_income.empty:
        fact_income["income_date"] = pd.to_datetime(fact_income["income_date"]).dt.strftime("%Y-%m-%d")

    fact_budgets = budgets_df.copy()
    if not fact_budgets.empty:
        fact_budgets["category_id"] = fact_budgets["category"].map(cat_map)

    paths = {
        "dim_categories": output_dir / "dim_categories.csv",
        "fact_expenses": output_dir / "fact_expenses.csv",
        "fact_income": output_dir / "fact_income.csv",
        "fact_budgets": output_dir / "fact_budgets.csv",
    }

    dim_categories.to_csv(paths["dim_categories"], index=False)
    fact_expenses.to_csv(paths["fact_expenses"], index=False)
    fact_income.to_csv(paths["fact_income"], index=False)
    fact_budgets.to_csv(paths["fact_budgets"], index=False)
    return paths
