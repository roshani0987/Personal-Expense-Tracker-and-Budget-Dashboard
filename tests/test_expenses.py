"""Automated tests for ExpenseManager, data cleaning, and CSV reconciliation."""

from pathlib import Path
import shutil
import pandas as pd
import pytest

from backend.analytics import calculate_kpis, get_category_breakdown, get_monthly_trend
from backend.category_manager import categorise_expense
from backend.data_cleaning import clean_expenses_dataframe
from backend.database import DatabaseManager
from backend.expense_manager import ExpenseManager, ValidationError


SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_expenses.csv"


@pytest.fixture()
def temp_env(tmp_path: Path):
    """Create an isolated temporary data directory seeded with sample_expenses.csv."""
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(SAMPLE_CSV, data_dir / "sample_expenses.csv")
    db = DatabaseManager(data_dir=data_dir, use_oracle=False)
    mgr = ExpenseManager(db)
    return db, mgr


def test_crud_operations(temp_env):
    db, mgr = temp_env
    initial_count = len(mgr.get_expenses())

    # Create
    new_id = mgr.add_expense(
        expense_date="2026-12-10",
        amount=450.50,
        category="Food",
        payment_method="UPI",
        description="Campus canteen lunch",
        transaction_type="EXPENSE",
    )
    
    assert new_id > 0
    assert len(mgr.get_expenses()) == initial_count + 1

    # Read
    created = mgr.get_expense_by_id(new_id)
    assert created is not None
    assert created["amount"] == 450.50
    assert created["category"] == "Food"

    # Update
    updated_ok = mgr.update_expense(
        expense_id=new_id,
        expense_date="2026-12-11",
        amount=500.00,
        category="Entertainment",
        payment_method="Credit Card",
        description="Movie night ticket",
        transaction_type="EXPENSE",
    )
    assert updated_ok is True
    updated = mgr.get_expense_by_id(new_id)
    assert updated["amount"] == 500.00
    assert updated["category"] == "Entertainment"

    # Delete
    deleted_ok = mgr.delete_expense(new_id)
    assert deleted_ok is True
    assert mgr.get_expense_by_id(new_id) is None
    assert len(mgr.get_expenses()) == initial_count


def test_refund_reduces_net_spending(temp_env):
    db, mgr = temp_env
    mgr.add_expense("2026-12-02", 2000.0, "Shopping", "Credit Card", "Winter jacket", "EXPENSE")
    mgr.add_expense("2026-12-03", 500.0, "Shopping", "Credit Card", "Partial refund on jacket", "REFUND")

    dec_df = mgr.get_expenses(start_date="2026-12-01", end_date="2026-12-31", categories=["Shopping"])
    assert round(float(dec_df["net_amount"].sum()), 2) == 1500.0


def test_validation_rejects_invalid_inputs(temp_env):
    _, mgr = temp_env
    with pytest.raises(ValidationError):
        mgr.add_expense("2026-12-10", 0, "Food", "UPI", "Zero amount")

    with pytest.raises(ValidationError):
        mgr.add_expense("not-a-date", 100, "Food", "UPI", "Bad date")

    with pytest.raises(ValidationError):
        mgr.add_expense("2026-12-10", 100, "Food", "", "Missing payment method")


def test_auto_categorisation_and_cleaning():
    assert categorise_expense("Swiggy dinner order", "") == "Food"
    assert categorise_expense("Metro card recharge", "Uncategorised") == "Travel"
    assert categorise_expense("Random unknown thing", None) == "Other"

    messy = pd.DataFrame(
        [
            {"expense_id": 1, "expense_date": "2026-10-05", "amount": 300, "transaction_type": "EXPENSE", "category": "", "payment_method": "", "description": "Swiggy lunch"},
            {"expense_id": 2, "expense_date": "2026-10-05", "amount": 300, "transaction_type": "EXPENSE", "category": "", "payment_method": "", "description": "Swiggy lunch"},
            {"expense_id": 3, "expense_date": "bad-date", "amount": 100, "transaction_type": "EXPENSE", "category": "Food", "payment_method": "UPI", "description": "Invalid date"},
            {"expense_id": 4, "expense_date": "2026-10-06", "amount": -120, "transaction_type": "", "category": "Shopping", "payment_method": "Credit Card", "description": "Shirt refund"},
        ]
    )
    cleaned, summary = clean_expenses_dataframe(messy, deduplicate_content=True)
    assert summary.invalid_dates_dropped == 1
    assert summary.duplicates_removed == 1
    assert summary.missing_categories_auto_filled >= 1
    assert len(cleaned) == 2
    assert set(cleaned["transaction_type"]) == {"EXPENSE", "REFUND"}
    assert round(float(cleaned["net_amount"].sum()), 2) == 180.0


def test_monthly_totals_reconcile_with_source_csv(temp_env):
    db, _ = temp_env
    raw_csv = pd.read_csv(SAMPLE_CSV)
    raw_csv["expense_month"] = pd.to_datetime(raw_csv["expense_date"]).dt.strftime("%Y-%m")
    raw_monthly = raw_csv.groupby("expense_month")["amount"].sum().to_dict()

    expenses_df = db.fetch_expenses()
    trend_df = get_monthly_trend(expenses_df)
    python_monthly = dict(zip(trend_df["expense_month"], trend_df["net_spending"]))

    for month, raw_total in raw_monthly.items():
        assert round(float(python_monthly[month]), 2) == round(float(raw_total), 2)

    # Verify KPI consistency and category breakdown
    kpis_oct = calculate_kpis(expenses_df, db.fetch_income(), db.fetch_budgets(), target_month="2026-10")
    assert kpis_oct["total_expenses"] == 23850.00
    assert kpis_oct["total_refunds"] == 900.00
    cat_oct = get_category_breakdown(expenses_df, target_month="2026-10")
    assert round(float(cat_oct["net_spent"].sum()), 2) == 23850.00
