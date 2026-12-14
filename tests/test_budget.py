"""Automated tests for BudgetManager and monthly/category budget breach detection."""

from pathlib import Path
import shutil
import pytest

from backend.budget_manager import BudgetManager
from backend.database import DatabaseManager
from backend.expense_manager import ExpenseManager


SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_expenses.csv"


@pytest.fixture()

def budget_env(tmp_path: Path):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(SAMPLE_CSV, data_dir / "sample_expenses.csv")
    db = DatabaseManager(data_dir=data_dir, use_oracle=False)
    exp_mgr = ExpenseManager(db)
    bud_mgr = BudgetManager(db, exp_mgr)
    return db, exp_mgr, bud_mgr


def test_october_budget_breach_detected(budget_env):
    _, _, bud_mgr = budget_env
    breaches, msg = bud_mgr.detect_budget_breaches("2026-10")
    assert breaches == 2  # OVERALL (23850 > 22000) and Shopping (4900 > 4000)
    assert "WARNING" in msg

    status = bud_mgr.calculate_budget_status("2026-10")
    assert status["overall_breached"] is True
    assert status["overall_exceeded_by"] == 1850.00
    assert status["overall_utilization_pct"] == round((23850.00 / 22000.00) * 100, 2)

    cat_df = status["category_budgets"]
    shopping_row = cat_df[cat_df["category"] == "Shopping"].iloc[0]
    assert bool(shopping_row["is_breached"]) is True
    assert shopping_row["net_spent"] == 4900.00
    assert shopping_row["exceeded_by"] == 900.00


def test_september_within_budget(budget_env):
    _, _, bud_mgr = budget_env
    breaches, msg = bud_mgr.detect_budget_breaches("2026-09")
    assert breaches == 0
    assert "OK" in msg

    status = bud_mgr.calculate_budget_status("2026-09")
    assert status["overall_breached"] is False
    assert status["total_net_spent"] == 12890.00
    assert status["overall_remaining"] == 11110.00


def test_set_and_update_budget(budget_env):
    _, _, bud_mgr = budget_env
    bud_mgr.set_budget("2026-10", 30000.00, category=None)
    bud_mgr.set_budget("2026-10", 6000.00, category="Shopping")

    breaches, _ = bud_mgr.detect_budget_breaches("2026-10")
    assert breaches == 0

    status = bud_mgr.calculate_budget_status("2026-10")
    assert status["overall_breached"] is False
    assert status["overall_limit"] == 30000.00


def test_budget_input_validation(budget_env):
    _, _, bud_mgr = budget_env
    with pytest.raises(ValueError):
        bud_mgr.set_budget("2026-13", 5000.00)

    with pytest.raises(ValueError):
        bud_mgr.set_budget("2026-10", -100.00)
