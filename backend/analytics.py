"""Financial analytics module using Pandas for KPIs, trends, and comparisons."""

from __future__ import annotations

import calendar
from typing import Any, Dict, Optional


import pandas as pd


def calculate_kpis(
    expenses_df: pd.DataFrame,
    
    income_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
    target_month: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute core dashboard KPIs for a selected month or all-time."""
    if target_month and target_month != "ALL":
        exp_slice = (
            expenses_df[expenses_df["expense_month"] == target_month]
            if not expenses_df.empty
            else expenses_df
        )
        inc_slice = (
            income_df[income_df["income_month"] == target_month]
            if not income_df.empty
            else income_df

        )
        bud_slice = (
            budgets_df[(budgets_df["budget_month"] == target_month) & (budgets_df["category"] == "OVERALL")]
            if not budgets_df.empty
            else pd.DataFrame()

        )
    else:
        exp_slice = expenses_df
        inc_slice = income_df
        bud_slice = (
            budgets_df[budgets_df["category"] == "OVERALL"]
            if not budgets_df.empty
            else pd.DataFrame()
            
        )

    total_income = round(float(inc_slice["amount"].sum()), 2) if not inc_slice.empty else 0.0
    gross_expenses = (
        round(float(exp_slice.loc[exp_slice["transaction_type"] == "EXPENSE", "amount"].sum()), 2)
        if not exp_slice.empty
        else 0.0

    )
    total_refunds = (
        round(float(exp_slice.loc[exp_slice["transaction_type"] == "REFUND", "amount"].sum()), 2)
        if not exp_slice.empty
        else 0.0

    )
    total_expenses = round(float(exp_slice["net_amount"].sum()), 2) if not exp_slice.empty else 0.0
    remaining_balance = round(total_income - total_expenses, 2)

    monthly_budget = round(float(bud_slice["budget_limit"].sum()), 2) if not bud_slice.empty else 0.0
    budget_utilization_pct = (
        round((total_expenses / monthly_budget) * 100, 2) if monthly_budget > 0 else 0.0
    )

    return {
        "total_income": total_income,
        "gross_expenses": gross_expenses,
        "total_refunds": total_refunds,
        "total_expenses": total_expenses,
        "remaining_balance": remaining_balance,
        "monthly_budget": monthly_budget,
        "budget_utilization_pct": budget_utilization_pct,
        "transaction_count": int(len(exp_slice)),
    }


def get_category_breakdown(
    expenses_df: pd.DataFrame,
    target_month: Optional[str] = None,
) -> pd.DataFrame:
    """Return net spending grouped by category (descending)."""
    if expenses_df.empty:
        return pd.DataFrame(columns=["category", "net_spent", "transaction_count", "share_pct"])

    df = (
        expenses_df[expenses_df["expense_month"] == target_month]
        if target_month and target_month != "ALL"
        else expenses_df
    )

    if df.empty:
        return pd.DataFrame(columns=["category", "net_spent", "transaction_count", "share_pct"])

    grouped = (
        df.groupby("category", as_index=False)
        .agg(
            net_spent=("net_amount", "sum"),
            transaction_count=("expense_id", "count"),
        )
        .sort_values(by="net_spent", ascending=False)
        .reset_index(drop=True)
    )

    grouped["net_spent"] = grouped["net_spent"].round(2)
    positive_total = grouped["net_spent"].clip(lower=0).sum()
    grouped["share_pct"] = (
        (grouped["net_spent"].clip(lower=0) / positive_total) * 100 if positive_total > 0 else 0.0
    ).round(2)
    return grouped


def get_monthly_trend(
    expenses_df: pd.DataFrame,
    income_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Return monthly net spending, gross spending, refunds, and income sorted chronologically."""
    if expenses_df.empty:
        return pd.DataFrame(
            columns=["expense_month", "gross_spending", "total_refunds", "net_spending", "total_income"]
        )

    df = expenses_df.copy()
    df["gross_part"] = df.apply(
        lambda r: float(r["amount"]) if r["transaction_type"] == "EXPENSE" else 0.0, axis=1
    )

    df["refund_part"] = df.apply(
        lambda r: float(r["amount"]) if r["transaction_type"] == "REFUND" else 0.0, axis=1
    )

    trend = (
        df.groupby("expense_month", as_index=False)
        .agg(
            gross_spending=("gross_part", "sum"),
            total_refunds=("refund_part", "sum"),
            net_spending=("net_amount", "sum"),
            transaction_count=("expense_id", "count"),
        )
        .sort_values(by="expense_month")
        .reset_index(drop=True)
    )

    if income_df is not None and not income_df.empty:
        inc_monthly = (
            income_df.groupby("income_month", as_index=False)
            .agg(total_income=("amount", "sum"))
            .rename(columns={"income_month": "expense_month"})
        )
        
        trend = trend.merge(inc_monthly, on="expense_month", how="left")
        trend["total_income"] = trend["total_income"].fillna(0.0)
    else:
        trend["total_income"] = 0.0

    for col in ["gross_spending", "total_refunds", "net_spending", "total_income"]:
        trend[col] = trend[col].round(2)
    return trend


def get_highest_spending_category(
    expenses_df: pd.DataFrame,
    target_month: Optional[str] = None,
) -> Tuple[str, float]:
    """Identify the category with the highest net spending."""
    breakdown = get_category_breakdown(expenses_df, target_month=target_month)
    if breakdown.empty:
        return "N/A", 0.0
    top = breakdown.iloc[0]
    return str(top["category"]), round(float(top["net_spent"]), 2)


def get_average_daily_expense(
    expenses_df: pd.DataFrame,
    target_month: Optional[str] = None,
) -> float:
    """Calculate average daily net spending over calendar days in target month or active range."""
    if expenses_df.empty:
        return 0.0

    if target_month and target_month != "ALL":
        df = expenses_df[expenses_df["expense_month"] == target_month]
        if df.empty:
            return 0.0
        year, month = map(int, target_month.split("-"))
        days_in_month = calendar.monthrange(year, month)[1]
        return round(float(df["net_amount"].sum()) / days_in_month, 2)

    min_date = expenses_df["expense_date"].min()
    max_date = expenses_df["expense_date"].max()
    total_days = max(1, (max_date - min_date).days + 1)
    return round(float(expenses_df["net_amount"].sum()) / total_days, 2)


def get_monthly_comparison(
    expenses_df: pd.DataFrame,
    month_a: str,
    month_b: str,
) -> pd.DataFrame:
    """Compare category-wise net spending between two months."""
    cat_a = get_category_breakdown(expenses_df, target_month=month_a)[["category", "net_spent"]].rename(
        columns={"net_spent": month_a}
    )
    cat_b = get_category_breakdown(expenses_df, target_month=month_b)[["category", "net_spent"]].rename(
        columns={"net_spent": month_b}
    )
    merged = cat_a.merge(cat_b, on="category", how="outer").fillna(0.0)
    merged["difference"] = (merged[month_b] - merged[month_a]).round(2)
    merged["pct_change"] = merged.apply(
        lambda r: round(((r[month_b] - r[month_a]) / r[month_a]) * 100, 2)
        if r[month_a] > 0
        else (100.0 if r[month_b] > 0 else 0.0),
        axis=1,
    )
    return merged.sort_values(by=month_b, ascending=False).reset_index(drop=True)


def get_payment_method_breakdown(
    expenses_df: pd.DataFrame,
    target_month: Optional[str] = None,
) -> pd.DataFrame:
    """Aggregate net spending by payment method."""
    if expenses_df.empty:
        return pd.DataFrame(columns=["payment_method", "net_spent", "transaction_count"])

    df = (
        expenses_df[expenses_df["expense_month"] == target_month]
        if target_month and target_month != "ALL"
        else expenses_df
    )
    if df.empty:
        return pd.DataFrame(columns=["payment_method", "net_spent", "transaction_count"])

    grouped = (
        df.groupby("payment_method", as_index=False)
        .agg(
            net_spent=("net_amount", "sum"),
            transaction_count=("expense_id", "count"),
        )
        .sort_values(by="net_spent", ascending=False)
        .reset_index(drop=True)
    )
    grouped["net_spent"] = grouped["net_spent"].round(2)
    return grouped
