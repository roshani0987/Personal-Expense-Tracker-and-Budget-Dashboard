# Data Quality & Reconciliation Report

## 1. Source Dataset Audit (`data/sample_expenses.csv`)
Executed via `backend/data_cleaning.py: 
clean_expenses_dataframe()` on the 32-row source dataset:

| Quality Dimension | Observed Count | Handling Strategy |
| :--- | :---: | :--- |
| Total Input Rows | 32 | Loaded from `data/sample_expenses.csv` |
| Total Output Rows | 32 | All valid records retained after normalization |
| Invalid Dates Dropped | 0 | `pd.to_datetime(..., errors='coerce')` |

| Zero / Non-Numeric Amounts Dropped | 0 | Numeric coercion + non-zero validation |
| Duplicate Records Removed | 0 | Deduplication by `expense_id` and content tuple |
| Missing / Uncategorised Categories Auto-Filled | 3 | Keyword-based classification in `category_manager.py` |
| Missing Payment Methods Filled | 0 | Default fallback to `UPI` when missing |
| Missing Descriptions Filled | 0 | Default placeholder `"No description provided"` |
| Refund Transactions Normalized | 3 | Negative amounts / `REFUND` rows normalized to positive `amount` with negative `net_amount` |

## 2. Specific Data Quality Issues Handled
1. **Uncategorised & Blank Categories (3 rows):**
   - `expense_id = 8` (`"Swiggy dinner order and coffee with friends"`, blank category) → Auto-categorised as **Food**.
   - `expense_id = 19` (`"Amazon stationery and notebook bundle"`, `"Uncategorised"`) → Auto-categorised as **Education**.
   - `expense_id = 27` (`"Coffee shop study session and snacks"`, blank category) → Auto-categorised as **Food**.
2. **Refund Sign Normalization (3 rows):**
   - `expense_id = 5` (`-1200.00`, Shopping refund in `2026-09`)
   - `expense_id = 15` (`-900.00`, Shopping cashback refund in `2026-10`)
   - `expense_id = 24` (`-650.00`, Shopping cancellation refund in `2026-11`)
   - Stored with positive `amount` (`1200.00`, `900.00`, `650.00`), `transaction_type = 'REFUND'`, and signed `net_amount` (`-1200.00`, `-900.00`, `-650.00`) so gross spending, total refunds, and net spending all reconcile cleanly.
   
3. **Month-End Boundary Dates:**
   - Verified boundary transactions on `2026-09-30`, `2026-10-31`, and `2026-11-30` are grouped into their exact `YYYY-MM` period without off-by-one timezone shifts.

## 3. Source CSV vs Python Monthly Reconciliation
| Month | Raw CSV Sum (₹) | Python Gross (₹) | Python Refunds (₹) | Python Net Spending (₹) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `2026-09` | 12,890.00 | 14,090.00 | 1,200.00 | 12,890.00 | Reconciled |
| `2026-10` | 23,850.00 | 24,750.00 | 900.00 | 23,850.00 | Reconciled |
| `2026-11` | 11,950.00 | 12,600.00 | 650.00 | 11,950.00 | Reconciled |
| `2026-12` | 8,440.00 | 8,440.00 | 0.00 | 8,440.00 | Reconciled |
