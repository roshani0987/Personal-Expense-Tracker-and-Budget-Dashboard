# Automated & Functional Test Cases

## Automated `pytest` Suite (`tests/test_expenses.py`, `tests/test_budget.py`)

| Test ID | Test Function | What It Verifies | Status |
| :--- | :--- | :--- | :---: |
| TC-01 | `test_crud_operations` | Adding, reading, updating, and deleting an expense transaction persists accurately | Pass |
| TC-02 | `test_refund_reduces_net_spending` | Refund entries reduce net category and monthly spending accurately | Pass |
| TC-03 | `test_validation_rejects_invalid_inputs` | Zero amounts, malformed dates, and empty payment methods raise `ValidationError` | Pass |
| TC-04 | `test_auto_categorisation_and_cleaning` | Keyword auto-categorisation, duplicate removal, invalid-date dropping, and negative-refund normalization | Pass |
| TC-05 | `test_monthly_totals_reconcile_with_source_csv` | Python monthly net totals and category sums match `data/sample_expenses.csv` exactly | Pass |
| TC-06 | `test_october_budget_breach_detected` | Breach check flags 2 breaches in `2026-10` (Overall by ₹1,850.00, Shopping by ₹900.00) | Pass |
| TC-07 | `test_september_within_budget` | Breach check returns 0 breaches for `2026-09` (₹12,890.00 spent vs ₹24,000.00 limit) | Pass |
| TC-08 | `test_set_and_update_budget` | Raising overall and Shopping limits clears previously flagged breaches | Pass |
| TC-09 | `test_budget_input_validation` | Invalid month format (`2026-13`) and negative limits raise `ValueError` | Pass |

## Manual / UI Verification Scenarios
- **Streamlit Launch & Render:** Verify `streamlit run frontend/app.py` starts without runtime errors and renders the dark violet financial dashboard.
- **Interactive Navigation:** Verify all 6 sidebar pages (*Dashboard Home*, *Add Expense*, *Budget Management*, *Transaction History*, *Analytics*, *Reports*) render real data from the backend.
- **CSV & Power BI Export:** Verify downloading full expenses CSV, filtered CSV, monthly summary CSV, and generating star-schema Power BI CSV files in `exports/powerbi/`.
