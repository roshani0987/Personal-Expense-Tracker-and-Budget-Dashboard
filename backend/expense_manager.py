"""Expense management module: validation, CRUD operations, search, filter, and sorting."""

from __future__ import annotations

from datetime import date, datetime

from typing import Any, Dict, List, Optional, Tuple
import pandas as pd


from backend.category_manager import STANDARD_CATEGORIES, categorise_expense
from backend.database import DatabaseManager


class ValidationError(ValueError):
    """Raised when transaction input fails validation."""


def validate_expense_input(
    expense_date: Any,
    amount: Any,
    category: Optional[str],
    payment_method: str,
    description: Optional[str],
    transaction_type: str = "EXPENSE",
) -> Dict[str, Any]:
    """Validate and normalize expense/refund payload before persistence."""
    # Validate date
    if isinstance(expense_date, (date, datetime)):
        parsed_date = expense_date.strftime("%Y-%m-%d")
    else:
        parsed_dt = pd.to_datetime(expense_date, errors="coerce")
        if pd.isna(parsed_dt):
            raise ValidationError("Invalid expense date. Use YYYY-MM-DD format.")
        parsed_date = parsed_dt.strftime("%Y-%m-%d")

    # Validate amount
    try:
        numeric_amount = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Amount must be a valid number.") from exc

    if numeric_amount == 0:
        raise ValidationError("Amount cannot be zero.")

    # Normalize transaction type & amount sign
    tx_type = (transaction_type or "EXPENSE").strip().upper()
    if numeric_amount < 0:
        tx_type = "REFUND"
        numeric_amount = abs(numeric_amount)
    if tx_type not in {"EXPENSE", "REFUND"}:
        raise ValidationError("Transaction type must be EXPENSE or REFUND.")

    # Validate / auto-categorise category
    clean_desc = (description or "").strip()
    resolved_category = categorise_expense(clean_desc, category)
    if resolved_category not in STANDARD_CATEGORIES:
        raise ValidationError(f"Unsupported category: {category}")

    clean_pm = (payment_method or "").strip()
    if not clean_pm:
        raise ValidationError("Payment method is required.")

    if not clean_desc:
        clean_desc = "No description provided"

    return {
        "expense_date": parsed_date,
        "amount": round(numeric_amount, 2),
        "transaction_type": tx_type,
        "category": resolved_category,
        "payment_method": clean_pm,
        "description": clean_desc,
    }


class ExpenseManager:
    """Service layer for managing expense and refund transactions."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def add_expense(
        self,
        expense_date: Any,
        amount: Any,
        category: Optional[str],
        payment_method: str,
        description: Optional[str],
        transaction_type: str = "EXPENSE",
    ) -> int:
        payload = validate_expense_input(
            expense_date=expense_date,
            amount=amount,
            category=category,
            payment_method=payment_method,
            description=description,
            transaction_type=transaction_type,
        )
        return self.db.insert_expense(**payload)

    def update_expense(
        self,
        expense_id: int,
        expense_date: Any,
        amount: Any,
        category: Optional[str],
        payment_method: str,
        description: Optional[str],
        transaction_type: str = "EXPENSE",
    ) -> bool:
        payload = validate_expense_input(
            expense_date=expense_date,
            amount=amount,
            category=category,
            payment_method=payment_method,
            description=description,
            transaction_type=transaction_type,
        )
        return self.db.update_expense(expense_id=int(expense_id), **payload)

    def delete_expense(self, expense_id: int) -> bool:
        return self.db.delete_expense(int(expense_id))

    def get_expenses(
        self,
        search_query: str = "",
        categories: Optional[List[str]] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
        transaction_type: Optional[str] = None,
        sort_by: str = "Date (Newest First)",
    ) -> pd.DataFrame:
        df = self.db.fetch_expenses()
        if df.empty:
            return df

        filtered = df.copy()

        if search_query and search_query.strip():
            q = search_query.strip().lower()
            mask = (
                filtered["description"].str.lower().str.contains(q, na=False)
                | filtered["category"].str.lower().str.contains(q, na=False)
                | filtered["payment_method"].str.lower().str.contains(q, na=False)
            )
            filtered = filtered.loc[mask]

        if categories:
            filtered = filtered[filtered["category"].isin(categories)]

        if transaction_type and transaction_type != "ALL":
            filtered = filtered[filtered["transaction_type"] == transaction_type]

        if start_date is not None:
            start_ts = pd.to_datetime(start_date)
            filtered = filtered[filtered["expense_date"] >= start_ts]

        if end_date is not None:
            end_ts = pd.to_datetime(end_date)
            filtered = filtered[filtered["expense_date"] <= end_ts]

        if sort_by == "Amount (High to Low)":
            filtered = filtered.sort_values(by="net_amount", ascending=False)
        elif sort_by == "Amount (Low to High)":
            filtered = filtered.sort_values(by="net_amount", ascending=True)
        elif sort_by == "Date (Oldest First)":
            filtered = filtered.sort_values(by=["expense_date", "expense_id"], ascending=[True, True])
        else:
            filtered = filtered.sort_values(by=["expense_date", "expense_id"], ascending=[False, False])

        return filtered.reset_index(drop=True)

    def get_expense_by_id(self, expense_id: int) -> Optional[Dict[str, Any]]:
        df = self.db.fetch_expenses()
        if df.empty:
            return None
        match = df[df["expense_id"] == int(expense_id)]
        if match.empty:
            return None
        return match.iloc[0].to_dict()
