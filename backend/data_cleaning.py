"""Data cleaning, normalization, duplicate handling, and quality reporting."""

from __future__ import annotations

from dataclasses import dataclass, asdict

from typing import Any, Dict, Tuple
import pandas as pd

from backend.category_manager import categorise_expense, PAYMENT_METHODS


@dataclass
class DataQualitySummary:
    """Tracks data cleaning actions and quality metrics."""

    total_rows_input: int = 0
    total_rows_output: int = 0
    invalid_dates_dropped: int = 0
    zero_or_invalid_amounts_dropped: int = 0
    duplicates_removed: int = 0
    missing_categories_auto_filled: int = 0
    missing_payment_methods_filled: int = 0
    missing_descriptions_filled: int = 0
    refunds_detected_and_normalized: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _detect_refund_row(row: pd.Series) -> str:
    """Determine whether a row represents an EXPENSE or REFUND."""
    raw_type = str(row.get("transaction_type", "")).strip().upper()
    if raw_type == "REFUND":
        return "REFUND"
    amount = row.get("amount", 0)
    if pd.notna(amount) and float(amount) < 0:
        return "REFUND"
    desc = str(row.get("description", "")).lower()
    if raw_type not in {"EXPENSE", "REFUND"} and any(
        token in desc for token in ("refund", "cashback", "reversal", "chargeback")
    ):
        return "REFUND"
    return "EXPENSE"


def clean_expenses_dataframe(
    df: pd.DataFrame,
    deduplicate_content: bool = True,
) -> Tuple[pd.DataFrame, DataQualitySummary]:
    """
    Clean raw expense data:
    - Parse and validate dates
    - Normalize numeric amounts and refund signs
    - Auto-categorise missing/uncategorised rows
    - Fill missing payment methods and descriptions
    - Remove duplicate transactions
    """
    summary = DataQualitySummary()
    expected_cols = [
        "expense_id",
        "expense_date",
        "amount",
        "transaction_type",
        "category",
        "payment_method",
        "description",
    ]

    if df is None or df.empty:
        return pd.DataFrame(columns=expected_cols + ["net_amount"]), summary

    cleaned = df.copy()
    summary.total_rows_input = len(cleaned)

    # Ensure all expected columns exist
    for col in expected_cols:
        if col not in cleaned.columns:
            cleaned[col] = None

    # Trim string columns
    for col in ["transaction_type", "category", "payment_method", "description"]:
        cleaned[col] = cleaned[col].apply(
            lambda v: str(v).strip() if pd.notna(v) and str(v).strip().lower() != "nan" else ""
        )

    # Parse dates and drop invalid dates
    cleaned["expense_date"] = pd.to_datetime(cleaned["expense_date"], errors="coerce")
    invalid_date_mask = cleaned["expense_date"].isna()
    summary.invalid_dates_dropped = int(invalid_date_mask.sum())
    cleaned = cleaned.loc[~invalid_date_mask].copy()

    # Parse amounts and drop zero / NaN amounts
    cleaned["amount"] = pd.to_numeric(cleaned["amount"], errors="coerce")
    invalid_amt_mask = cleaned["amount"].isna() | (cleaned["amount"] == 0)
    summary.zero_or_invalid_amounts_dropped = int(invalid_amt_mask.sum())
    cleaned = cleaned.loc[~invalid_amt_mask].copy()

    if cleaned.empty:
        return pd.DataFrame(columns=expected_cols + ["net_amount"]), summary

    # Normalize transaction_type and handle refunds accurately
    detected_types = cleaned.apply(_detect_refund_row, axis=1)
    was_negative_or_implicit_refund = (
        (cleaned["amount"] < 0)
        | (
            (cleaned["transaction_type"].str.upper() != "REFUND")
            & (detected_types == "REFUND")
        )
    )
    summary.refunds_detected_and_normalized = int(
        (detected_types == "REFUND").sum()
    )
    cleaned["transaction_type"] = detected_types
    # Store positive magnitude in amount, signed value in net_amount
    cleaned["amount"] = cleaned["amount"].abs().round(2)
    cleaned["net_amount"] = cleaned.apply(
        lambda r: -abs(float(r["amount"]))
        if r["transaction_type"] == "REFUND"
        else abs(float(r["amount"])),
        axis=1,
    ).round(2)

    # Fill missing / uncategorised categories using keyword engine
    missing_cat_mask = cleaned["category"].isin(["", "Uncategorised", "Uncategorized", "N/A"])
    summary.missing_categories_auto_filled = int(missing_cat_mask.sum())
    cleaned["category"] = cleaned.apply(
        lambda r: categorise_expense(r["description"], r["category"]),
        axis=1,
    )

    # Fill missing payment methods
    missing_pm_mask = cleaned["payment_method"] == ""
    summary.missing_payment_methods_filled = int(missing_pm_mask.sum())
    cleaned.loc[missing_pm_mask, "payment_method"] = "UPI"
    cleaned["payment_method"] = cleaned["payment_method"].apply(
        lambda pm: pm if pm in PAYMENT_METHODS else pm.title()
    )

    # Fill missing descriptions
    missing_desc_mask = cleaned["description"] == ""
    summary.missing_descriptions_filled = int(missing_desc_mask.sum())
    cleaned.loc[missing_desc_mask, "description"] = "No description provided"

    # Remove duplicates
    before_dedup = len(cleaned)
    # First remove duplicate non-null expense_ids if present
    cleaned["expense_id"] = pd.to_numeric(cleaned["expense_id"], errors="coerce")
    has_id = cleaned["expense_id"].notna()
    if has_id.any():
        with_id = cleaned.loc[has_id].drop_duplicates(subset=["expense_id"], keep="first")
        without_id = cleaned.loc[~has_id]
        cleaned = pd.concat([with_id, without_id], ignore_index=True)

    if deduplicate_content:
        cleaned = cleaned.drop_duplicates(
            subset=["expense_date", "amount", "transaction_type", "category", "payment_method", "description"],
            keep="first",
        )
    summary.duplicates_removed = before_dedup - len(cleaned)

    # Assign sequential IDs to any missing expense_id rows
    cleaned = cleaned.sort_values(by=["expense_date", "expense_id"], ascending=[False, False]).reset_index(drop=True)
    if cleaned["expense_id"].isna().any():
        max_id = int(cleaned["expense_id"].max()) if cleaned["expense_id"].notna().any() else 0
        for idx in cleaned.index[cleaned["expense_id"].isna()]:
            max_id += 1
            cleaned.at[idx, "expense_id"] = max_id
    cleaned["expense_id"] = cleaned["expense_id"].astype(int)

    # Format expense_date consistently as date (Timestamp normalized)
    cleaned["expense_date"] = pd.to_datetime(cleaned["expense_date"]).dt.normalize()
    cleaned["expense_month"] = cleaned["expense_date"].dt.strftime("%Y-%m")

    summary.total_rows_output = len(cleaned)
    return cleaned, summary
