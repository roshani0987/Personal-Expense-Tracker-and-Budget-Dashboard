"""Database connectivity layer supporting Oracle SQL (python-oracledb) and CSV Demo Mode."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from dotenv import load_dotenv

try:
    import oracledb
except ImportError:  # pragma: no cover
    oracledb = None

from backend.category_manager import STANDARD_CATEGORIES
from backend.data_cleaning import clean_expenses_dataframe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


class DatabaseManager:
    """
    Unified persistence layer for Oracle SQL and CSV Demo Mode.

    - Uses parameterized SQL queries (:bind_var) for all Oracle operations.
    - Falls back gracefully to CSV Demo Mode when USE_ORACLE is false or Oracle
      is unreachable, exposing clear diagnostics.
    """

    def __init__(self, data_dir: Optional[Path] = None, use_oracle: Optional[bool] = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else PROJECT_ROOT / os.getenv("DATA_DIR", "data")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        env_use_oracle = os.getenv("USE_ORACLE", "false").strip().lower() in {"1", "true", "yes"}
        self.requested_oracle = env_use_oracle if use_oracle is None else use_oracle

        self.oracle_user = os.getenv("ORACLE_USER", "")
        self.oracle_password = os.getenv("ORACLE_PASSWORD", "")
        self.oracle_dsn = os.getenv("ORACLE_DSN", "")
        self.oracle_client_dir = os.getenv("ORACLE_CLIENT_DIR", "").strip()

        self.sample_expenses_path = self.data_dir / "sample_expenses.csv"
        self.demo_expenses_path = self.data_dir / "demo_expenses.csv"
        self.demo_budgets_path = self.data_dir / "demo_budgets.csv"
        self.demo_income_path = self.data_dir / "demo_income.csv"

        self.last_error: Optional[str] = None
        self.active_mode: str = "CSV Demo Mode"

        self._init_oracle_client_if_needed()
        self._ensure_demo_files()
        self._determine_mode()

    def _init_oracle_client_if_needed(self) -> None:
        if self.oracle_client_dir and oracledb is not None:
            try:
                oracledb.init_oracle_client(lib_dir=self.oracle_client_dir)
            except Exception as exc:
                self.last_error = f"Oracle Thick client init skipped: {exc}"

    def _determine_mode(self) -> None:
        if not self.requested_oracle:
            self.active_mode = "CSV Demo Mode"
            return
        ok, msg = self.test_oracle_connection()
        if ok:
            self.active_mode = "Oracle SQL"
            self.last_error = None
        else:
            self.active_mode = "CSV Demo Mode (Oracle Fallback)"
            self.last_error = msg

    def is_oracle_active(self) -> bool:
        return self.active_mode == "Oracle SQL"

    def _get_oracle_connection(self):
        if oracledb is None:
            raise RuntimeError("python-oracledb package is not installed.")
        if not (self.oracle_user and self.oracle_password and self.oracle_dsn):
            raise ValueError("Oracle credentials (ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN) are not configured.")
        return oracledb.connect(
            user=self.oracle_user,
            password=self.oracle_password,
            dsn=self.oracle_dsn,
        )

    def test_oracle_connection(self) -> Tuple[bool, str]:
        """Attempt an Oracle connection check and return status + user-friendly message."""
        if oracledb is None:
            return False, "python-oracledb is not installed."
        if not (self.oracle_user and self.oracle_password and self.oracle_dsn):
            return False, "Oracle environment variables are not configured; running in CSV Demo Mode."
        try:
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 FROM DUAL")
                    cur.fetchone()
            return True, "Connected to Oracle Database successfully."
        except Exception as exc:
            return False, f"Oracle connection unavailable ({exc}). Using CSV Demo Mode."

    def _ensure_demo_files(self) -> None:
        """Initialize demo CSV files if they do not exist."""
        if not self.demo_expenses_path.exists():
            if self.sample_expenses_path.exists():
                raw_df = pd.read_csv(self.sample_expenses_path)
                cleaned_df, _ = clean_expenses_dataframe(raw_df, deduplicate_content=True)
                self._save_demo_expenses(cleaned_df)
            else:
                empty = pd.DataFrame(
                    columns=[
                        "expense_id", "expense_date", "amount", "transaction_type",
                        "category", "payment_method", "description", "net_amount", "expense_month",
                    ]
                )
                empty.to_csv(self.demo_expenses_path, index=False)

        if not self.demo_budgets_path.exists():
            default_budgets = pd.DataFrame(
                [
                    {"budget_id": 1, "budget_month": "2026-09", "category": "OVERALL", "budget_limit": 24000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 2, "budget_month": "2026-09", "category": "Food", "budget_limit": 5500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 3, "budget_month": "2026-09", "category": "Shopping", "budget_limit": 4500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 4, "budget_month": "2026-09", "category": "Travel", "budget_limit": 3000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 5, "budget_month": "2026-09", "category": "Bills", "budget_limit": 5000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 6, "budget_month": "2026-10", "category": "OVERALL", "budget_limit": 22000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 7, "budget_month": "2026-10", "category": "Food", "budget_limit": 5500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 8, "budget_month": "2026-10", "category": "Shopping", "budget_limit": 4000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 9, "budget_month": "2026-10", "category": "Travel", "budget_limit": 3500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 10, "budget_month": "2026-10", "category": "Bills", "budget_limit": 5500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 11, "budget_month": "2026-11", "category": "OVERALL", "budget_limit": 25000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 12, "budget_month": "2026-11", "category": "Food", "budget_limit": 6000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 13, "budget_month": "2026-11", "category": "Shopping", "budget_limit": 4500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 14, "budget_month": "2026-11", "category": "Travel", "budget_limit": 3500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 15, "budget_month": "2026-11", "category": "Bills", "budget_limit": 5500.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 16, "budget_month": "2026-12", "category": "OVERALL", "budget_limit": 25000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 17, "budget_month": "2026-12", "category": "Food", "budget_limit": 6000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 18, "budget_month": "2026-12", "category": "Shopping", "budget_limit": 4000.0, "breach_flag": "N", "breach_amount": 0.0},
                    {"budget_id": 19, "budget_month": "2026-12", "category": "Bills", "budget_limit": 5500.0, "breach_flag": "N", "breach_amount": 0.0},
                ]
            )
            default_budgets.to_csv(self.demo_budgets_path, index=False)

        if not self.demo_income_path.exists():
            default_income = pd.DataFrame(
                [
                    {"income_id": 1, "income_date": "2026-09-01", "source": "Monthly Allowance & Stipend", "amount": 28000.0, "description": "September student stipend"},
                    {"income_id": 2, "income_date": "2026-09-18", "source": "Freelance Web Project", "amount": 6500.0, "description": "Landing page freelance payout"},
                    {"income_id": 3, "income_date": "2026-10-01", "source": "Monthly Allowance & Stipend", "amount": 28000.0, "description": "October student stipend"},
                    {"income_id": 4, "income_date": "2026-10-20", "source": "Coding Contest Prize", "amount": 5000.0, "description": "College hackathon prize"},
                    {"income_id": 5, "income_date": "2026-11-01", "source": "Monthly Allowance & Stipend", "amount": 30000.0, "description": "November student allowance"},
                    {"income_id": 6, "income_date": "2026-11-15", "source": "Tutoring Income", "amount": 4500.0, "description": "Python tutoring sessions"},
                    {"income_id": 7, "income_date": "2026-12-01", "source": "Monthly Allowance & Stipend", "amount": 30000.0, "description": "December student allowance"},
                ]
            )
            default_income.to_csv(self.demo_income_path, index=False)

    def reset_demo_data(self) -> None:
        """Restore demo CSV files back to initial sample state."""
        for path in [self.demo_expenses_path, self.demo_budgets_path, self.demo_income_path]:
            if path.exists():
                path.unlink()
        self._ensure_demo_files()

    def _save_demo_expenses(self, df: pd.DataFrame) -> None:
        out = df.copy()
        if "expense_date" in out.columns and not out.empty:
            out["expense_date"] = pd.to_datetime(out["expense_date"]).dt.strftime("%Y-%m-%d")
        out.to_csv(self.demo_expenses_path, index=False)

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    def fetch_categories(self) -> List[str]:
        if self.is_oracle_active():
            try:
                with self._get_oracle_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT category_name FROM categories ORDER BY category_id")
                        rows = [r[0] for r in cur.fetchall()]
                        if rows:
                            return rows
            except Exception as exc:
                self.last_error = f"Oracle category fetch failed: {exc}"
        return list(STANDARD_CATEGORIES)

    # ------------------------------------------------------------------
    # Expenses CRUD
    # ------------------------------------------------------------------
    def fetch_expenses(self) -> pd.DataFrame:
        if self.is_oracle_active():
            query = """
                SELECT
                    e.expense_id,
                    e.expense_date,
                    e.amount,
                    e.transaction_type,
                    c.category_name AS category,
                    e.payment_method,
                    e.description
                FROM expenses e
                INNER JOIN categories c ON e.category_id = c.category_id
                ORDER BY e.expense_date DESC, e.expense_id DESC
            """
            try:
                with self._get_oracle_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(query)
                        cols = [d[0].lower() for d in cur.description]
                        rows = cur.fetchall()
                raw_df = pd.DataFrame(rows, columns=cols)
                cleaned, _ = clean_expenses_dataframe(raw_df, deduplicate_content=False)
                return cleaned
            except Exception as exc:
                self.last_error = f"Oracle fetch_expenses error: {exc}"

        raw_df = pd.read_csv(self.demo_expenses_path)
        cleaned, _ = clean_expenses_dataframe(raw_df, deduplicate_content=False)
        return cleaned

    def insert_expense(
        self,
        expense_date: str,
        amount: float,
        transaction_type: str,
        category: str,
        payment_method: str,
        description: str,
    ) -> int:
        if self.is_oracle_active():
            sql = """
                INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
                VALUES (
                    TO_DATE(:expense_date, 'YYYY-MM-DD'),
                    :amount,
                    :transaction_type,
                    (SELECT category_id FROM categories WHERE category_name = :category),
                    :payment_method,
                    :description
                )
                RETURNING expense_id INTO :new_id
            """
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    new_id = cur.var(int)
                    cur.execute(
                        sql,
                        {
                            "expense_date": expense_date,
                            "amount": float(amount),
                            "transaction_type": transaction_type,
                            "category": category,
                            "payment_method": payment_method,
                            "description": description,
                            "new_id": new_id,
                        },
                    )
                    conn.commit()
                    val = new_id.getvalue()
                    return int(val[0] if isinstance(val, list) else val)

        df = self.fetch_expenses()
        next_id = int(df["expense_id"].max()) + 1 if not df.empty else 1
        net_val = -abs(float(amount)) if transaction_type == "REFUND" else abs(float(amount))
        new_row = pd.DataFrame(
            [
                {
                    "expense_id": next_id,
                    "expense_date": pd.to_datetime(expense_date),
                    "amount": round(abs(float(amount)), 2),
                    "transaction_type": transaction_type,
                    "category": category,
                    "payment_method": payment_method,
                    "description": description,
                    "net_amount": round(net_val, 2),
                    "expense_month": pd.to_datetime(expense_date).strftime("%Y-%m"),
                }
            ]
        )
        updated = pd.concat([new_row, df], ignore_index=True)
        self._save_demo_expenses(updated)
        return next_id

    def update_expense(
        self,
        expense_id: int,
        expense_date: str,
        amount: float,
        transaction_type: str,
        category: str,
        payment_method: str,
        description: str,
    ) -> bool:
        if self.is_oracle_active():
            sql = """
                UPDATE expenses
                SET expense_date = TO_DATE(:expense_date, 'YYYY-MM-DD'),
                    amount = :amount,
                    transaction_type = :transaction_type,
                    category_id = (SELECT category_id FROM categories WHERE category_name = :category),
                    payment_method = :payment_method,
                    description = :description,
                    updated_at = CURRENT_TIMESTAMP
                WHERE expense_id = :expense_id
            """
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        sql,
                        {
                            "expense_id": int(expense_id),
                            "expense_date": expense_date,
                            "amount": float(amount),
                            "transaction_type": transaction_type,
                            "category": category,
                            "payment_method": payment_method,
                            "description": description,
                        },
                    )
                    affected = cur.rowcount
                    conn.commit()
                    return affected > 0

        df = self.fetch_expenses()
        mask = df["expense_id"] == int(expense_id)
        if not mask.any():
            return False

        net_val = -abs(float(amount)) if transaction_type == "REFUND" else abs(float(amount))
        df.loc[mask, "expense_date"] = pd.to_datetime(expense_date)
        df.loc[mask, "amount"] = round(abs(float(amount)), 2)
        df.loc[mask, "transaction_type"] = transaction_type
        df.loc[mask, "category"] = category
        df.loc[mask, "payment_method"] = payment_method
        df.loc[mask, "description"] = description
        df.loc[mask, "net_amount"] = round(net_val, 2)
        df.loc[mask, "expense_month"] = pd.to_datetime(expense_date).strftime("%Y-%m")
        self._save_demo_expenses(df)
        return True

    def delete_expense(self, expense_id: int) -> bool:
        if self.is_oracle_active():
            sql = "DELETE FROM expenses WHERE expense_id = :expense_id"
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, {"expense_id": int(expense_id)})
                    affected = cur.rowcount
                    conn.commit()
                    return affected > 0

        df = self.fetch_expenses()
        before = len(df)
        df = df[df["expense_id"] != int(expense_id)].copy()
        if len(df) == before:
            return False
        self._save_demo_expenses(df)
        return True

    # ------------------------------------------------------------------
    # Budgets & PL/SQL Check
    # ------------------------------------------------------------------
    def fetch_budgets(self, budget_month: Optional[str] = None) -> pd.DataFrame:
        if self.is_oracle_active():
            query = """
                SELECT
                    b.budget_id,
                    b.budget_month,
                    NVL(c.category_name, 'OVERALL') AS category,
                    b.budget_limit,
                    b.breach_flag,
                    b.breach_amount
                FROM budgets b
                LEFT JOIN categories c ON b.category_id = c.category_id
                WHERE (:budget_month IS NULL OR b.budget_month = :budget_month)
                ORDER BY b.budget_month DESC, category
            """
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, {"budget_month": budget_month})
                    cols = [d[0].lower() for d in cur.description]
                    return pd.DataFrame(cur.fetchall(), columns=cols)

        df = pd.read_csv(self.demo_budgets_path)
        if budget_month:
            df = df[df["budget_month"] == budget_month].copy()
        return df.reset_index(drop=True)

    def upsert_budget(self, budget_month: str, budget_limit: float, category: Optional[str] = None) -> None:
        scope = category if category and category != "OVERALL" else "OVERALL"
        if self.is_oracle_active():
            sql = """
                MERGE INTO budgets b
                USING (
                    SELECT
                        :budget_month AS budget_month,
                        (SELECT category_id FROM categories WHERE category_name = :category_name) AS category_id
                    FROM DUAL
                ) src
                ON (
                    b.budget_month = src.budget_month
                    AND NVL(b.category_id, -1) = NVL(src.category_id, -1)
                )
                WHEN MATCHED THEN
                    UPDATE SET b.budget_limit = :budget_limit
                WHEN NOT MATCHED THEN
                    INSERT (budget_month, category_id, budget_limit)
                    VALUES (src.budget_month, src.category_id, :budget_limit)
            """
            cat_param = None if scope == "OVERALL" else scope
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        sql,
                        {
                            "budget_month": budget_month,
                            "category_name": cat_param,
                            "budget_limit": float(budget_limit),
                        },
                    )
                    conn.commit()
            return

        df = pd.read_csv(self.demo_budgets_path)
        mask = (df["budget_month"] == budget_month) & (df["category"] == scope)
        if mask.any():
            df.loc[mask, "budget_limit"] = round(float(budget_limit), 2)
        else:
            next_id = int(df["budget_id"].max()) + 1 if not df.empty else 1
            new_row = pd.DataFrame(
                [
                    {
                        "budget_id": next_id,
                        "budget_month": budget_month,
                        "category": scope,
                        "budget_limit": round(float(budget_limit), 2),
                        "breach_flag": "N",
                        "breach_amount": 0.0,
                    }
                ]
            )
            df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(self.demo_budgets_path, index=False)

    def run_plsql_budget_check(self, budget_month: str) -> Tuple[int, str]:
        """Execute sp_check_monthly_budget in Oracle, or equivalent reconciliation in Demo mode."""
        if self.is_oracle_active():
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    breach_count = cur.var(int)
                    status_msg = cur.var(str)
                    cur.callproc("sp_check_monthly_budget", [budget_month, breach_count, status_msg])
                    return int(breach_count.getvalue()), str(status_msg.getvalue())

        expenses_df = self.fetch_expenses()
        budgets_df = pd.read_csv(self.demo_budgets_path)
        month_expenses = expenses_df[expenses_df["expense_month"] == budget_month]

        breaches = 0
        for idx in budgets_df.index[budgets_df["budget_month"] == budget_month]:
            scope = budgets_df.at[idx, "category"]
            limit = float(budgets_df.at[idx, "budget_limit"])
            if scope == "OVERALL":
                spent = float(month_expenses["net_amount"].sum()) if not month_expenses.empty else 0.0
            else:
                cat_rows = month_expenses[month_expenses["category"] == scope]
                spent = float(cat_rows["net_amount"].sum()) if not cat_rows.empty else 0.0

            if spent > limit:
                breaches += 1
                budgets_df.at[idx, "breach_flag"] = "Y"
                budgets_df.at[idx, "breach_amount"] = round(spent - limit, 2)
            else:
                budgets_df.at[idx, "breach_flag"] = "N"
                budgets_df.at[idx, "breach_amount"] = 0.0

        budgets_df.to_csv(self.demo_budgets_path, index=False)
        if breaches > 0:
            return breaches, f"WARNING: {breaches} budget breach(es) detected for {budget_month}"
        return 0, f"OK: All budgets within limits for {budget_month}"

    # ------------------------------------------------------------------
    # Income
    # ------------------------------------------------------------------
    def fetch_income(self) -> pd.DataFrame:
        if self.is_oracle_active():
            sql = """
                SELECT income_id, income_date, source, amount, description
                FROM income
                ORDER BY income_date DESC, income_id DESC
            """
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql)
                    cols = [d[0].lower() for d in cur.description]
                    df = pd.DataFrame(cur.fetchall(), columns=cols)
        else:
            df = pd.read_csv(self.demo_income_path)

        if df.empty:
            return pd.DataFrame(columns=["income_id", "income_date", "source", "amount", "description", "income_month"])

        df["income_date"] = pd.to_datetime(df["income_date"], errors="coerce")
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
        df["income_month"] = df["income_date"].dt.strftime("%Y-%m")
        return df

    def insert_income(self, income_date: str, source: str, amount: float, description: str) -> int:
        if self.is_oracle_active():
            sql = """
                INSERT INTO income (income_date, source, amount, description)
                VALUES (TO_DATE(:income_date, 'YYYY-MM-DD'), :source, :amount, :description)
                RETURNING income_id INTO :new_id
            """
            with self._get_oracle_connection() as conn:
                with conn.cursor() as cur:
                    new_id = cur.var(int)
                    cur.execute(
                        sql,
                        {
                            "income_date": income_date,
                            "source": source,
                            "amount": float(amount),
                            "description": description,
                            "new_id": new_id,
                        },
                    )
                    conn.commit()
                    val = new_id.getvalue()
                    return int(val[0] if isinstance(val, list) else val)

        df = pd.read_csv(self.demo_income_path)
        next_id = int(df["income_id"].max()) + 1 if not df.empty else 1
        new_row = pd.DataFrame(
            [
                {
                    "income_id": next_id,
                    "income_date": pd.to_datetime(income_date).strftime("%Y-%m-%d"),
                    "source": source.strip(),
                    "amount": round(float(amount), 2),
                    "description": description.strip(),
                }
            ]
        )
        df = pd.concat([new_row, df], ignore_index=True)
        df.to_csv(self.demo_income_path, index=False)
        return next_id
