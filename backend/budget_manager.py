"""Budget management module: monthly & category budgets, utilization, and breach checks."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from backend.database import DatabaseManager
from backend.expense_manager import ExpenseManager


MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class BudgetManager:
    """Service layer for managing monthly and category budgets."""

    def __init__(self, db: DatabaseManager, expense_manager: Optional[ExpenseManager] = None) -> None:
        self.db = db
        self.expense_manager = expense_manager or ExpenseManager(db)

    @staticmethod
    def validate_month(budget_month: str) -> str:
        cleaned = (budget_month or "").strip()
        if not MONTH_PATTERN.match(cleaned):
            raise ValueError("Budget month must follow YYYY-MM format (e.g., 2026-10).")
        return cleaned

    @staticmethod
    def validate_limit(budget_limit: Any) -> float:
        try:
            val = float(budget_limit)
        except (TypeError, ValueError) as exc:
            raise ValueError("Budget limit must be a valid positive number.") from exc
        if val <= 0:
            raise ValueError("Budget limit must be greater than zero.")
        return round(val, 2)

    def set_budget(self, budget_month: str, budget_limit: Any, category: Optional[str] = None) -> None:
        month = self.validate_month(budget_month)
        limit = self.validate_limit(budget_limit)
        self.db.upsert_budget(budget_month=month, budget_limit=limit, category=category)
        self.db.run_plsql_budget_check(month)

    def get_budgets(self, budget_month: Optional[str] = None) -> pd.DataFrame:
        return self.db.fetch_budgets(budget_month=budget_month)

    def calculate_budget_status(self, budget_month: str) -> Dict[str, Any]:
        """Compute overall and category-wise budget utilization and breaches for a month."""
        month = self.validate_month(budget_month)
        budgets_df = self.db.fetch_budgets(budget_month=month)
        expenses_df = self.db.fetch_expenses()
        month_exp = (
            expenses_df[expenses_df["expense_month"] == month].copy()
            if not expenses_df.empty
            else pd.DataFrame(columns=["category", "net_amount"])
        )

        total_net_spent = round(float(month_exp["net_amount"].sum()), 2) if not month_exp.empty else 0.0

        # Overall monthly budget
        overall_row = budgets_df[budgets_df["category"] == "OVERALL"] if not budgets_df.empty else pd.DataFrame()
        overall_limit = round(float(overall_row.iloc[0]["budget_limit"]), 2) if not overall_row.empty else 0.0
        overall_remaining = round(overall_limit - total_net_spent, 2) if overall_limit > 0 else 0.0
        overall_util = round((total_net_spent / overall_limit) * 100, 2) if overall_limit > 0 else 0.0
        overall_breached = overall_limit > 0 and total_net_spent > overall_limit

        # Category-wise budgets
        cat_rows: List[Dict[str, Any]] = []
        cat_budgets = budgets_df[budgets_df["category"] != "OVERALL"] if not budgets_df.empty else pd.DataFrame()

        for _, row in cat_budgets.iterrows():
            cat_name = str(row["category"])
            limit = round(float(row["budget_limit"]), 2)
            cat_spent = (
                round(float(month_exp.loc[month_exp["category"] == cat_name, "net_amount"].sum()), 2)
                if not month_exp.empty
                else 0.0
            )
            remaining = round(limit - cat_spent, 2)
            util = round((cat_spent / limit) * 100, 2) if limit > 0 else 0.0
            breached = cat_spent > limit
            exceeded_by = round(cat_spent - limit, 2) if breached else 0.0

            cat_rows.append(
                {
                    "category": cat_name,
                    "budget_limit": limit,
                    "net_spent": cat_spent,
                    "remaining_budget": remaining,
                    "utilization_pct": util,
                    "is_breached": breached,
                    "exceeded_by": exceeded_by,
                }
            )

        category_df = pd.DataFrame(cat_rows)
        breaches = [r for r in cat_rows if r["is_breached"]]

        return {
            "budget_month": month,
            "overall_limit": overall_limit,
            "total_net_spent": total_net_spent,
            "overall_remaining": overall_remaining,
            "overall_utilization_pct": overall_util,
            "overall_breached": overall_breached,
            "overall_exceeded_by": round(total_net_spent - overall_limit, 2) if overall_breached else 0.0,
            "category_budgets": category_df,
            "breach_count": len(breaches) + (1 if overall_breached else 0),
        }

    def detect_budget_breaches(self, budget_month: str) -> Tuple[int, str]:
        """Run database-level PL/SQL (or demo equivalent) budget breach check."""
        month = self.validate_month(budget_month)
        return self.db.run_plsql_budget_check(month)
