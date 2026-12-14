-- ============================================================================
-- Personal Expense Tracker & Budget Dashboard
-- File: database/expense_queries.sql
-- Purpose: Parameterized CRUD, Aggregation, Join, and Analytics SQL Queries
-- ============================================================================

-- 1. INSERT a new expense or refund (parameterized bind variables)
INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
VALUES (:expense_date, :amount, :transaction_type, :category_id, :payment_method, :description);

-- 2. UPDATE an existing expense transaction
UPDATE expenses
SET expense_date     = :expense_date,
    amount           = :amount,
    transaction_type = :transaction_type,
    category_id      = :category_id,
    payment_method   = :payment_method,
    description      = :description,
    updated_at       = CURRENT_TIMESTAMP
WHERE expense_id = :expense_id;

-- 3. DELETE an expense transaction
DELETE FROM expenses
WHERE expense_id = :expense_id;

-- 4. FETCH expenses joined with category names (newest first)
SELECT
    e.expense_id,
    TO_CHAR(e.expense_date, 'YYYY-MM-DD') AS expense_date,
    e.amount,
    CASE
        WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount)
        ELSE e.amount
    END AS net_amount,
    e.transaction_type,
    c.category_name AS category,
    e.payment_method,
    e.description
FROM expenses e
INNER JOIN categories c ON e.category_id = c.category_id
ORDER BY e.expense_date DESC, e.expense_id DESC;

-- 5. Monthly net expense aggregation (accurately handles refunds)
SELECT
    TO_CHAR(e.expense_date, 'YYYY-MM') AS expense_month,
    COUNT(*) AS transaction_count,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'EXPENSE' THEN e.amount ELSE 0 END) AS gross_spending,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN ABS(e.amount) ELSE 0 END) AS total_refunds,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END) AS net_spending
FROM expenses e
GROUP BY TO_CHAR(e.expense_date, 'YYYY-MM')
ORDER BY expense_month ASC;

-- 6. Category-wise net spending for a given month
SELECT
    c.category_name,
    COUNT(e.expense_id) AS tx_count,
    NVL(SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END), 0) AS net_spent
FROM categories c
LEFT JOIN expenses e
    ON c.category_id = e.category_id
   AND TO_CHAR(e.expense_date, 'YYYY-MM') = :target_month
GROUP BY c.category_name
ORDER BY net_spent DESC;

-- 7. Monthly Budget vs Actual Net Spending Reconciliation
SELECT
    b.budget_month,
    NVL(c.category_name, 'OVERALL') AS budget_scope,
    b.budget_limit,
    NVL(SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END), 0) AS actual_net_spent,
    b.budget_limit - NVL(SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END), 0) AS remaining_budget,
    ROUND(
        (NVL(SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END), 0) / b.budget_limit) * 100,
        2
    ) AS utilization_pct,
    b.breach_flag
FROM budgets b
LEFT JOIN categories c
    ON b.category_id = c.category_id
LEFT JOIN expenses e
    ON TO_CHAR(e.expense_date, 'YYYY-MM') = b.budget_month
   AND (b.category_id IS NULL OR e.category_id = b.category_id)
GROUP BY b.budget_month, c.category_name, b.budget_limit, b.breach_flag
ORDER BY b.budget_month DESC, budget_scope;
