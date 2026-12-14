-- ============================================================================
-- Personal Expense Tracker & Budget Dashboard
-- File: database/views.sql
-- Purpose: Analytical SQL views for Power BI and reporting
-- ============================================================================

CREATE OR REPLACE VIEW vw_expense_details AS
SELECT
    e.expense_id,
    e.expense_date,
    TO_CHAR(e.expense_date, 'YYYY-MM') AS expense_month,
    TO_CHAR(e.expense_date, 'YYYY')    AS expense_year,
    TO_CHAR(e.expense_date, 'Mon YYYY') AS month_label,
    e.amount                           AS raw_amount,
    CASE
        WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount)
        ELSE e.amount
    END                                AS net_amount,
    e.transaction_type,
    c.category_id,
    c.category_name,
    e.payment_method,
    e.description,
    e.created_at
FROM expenses e
INNER JOIN categories c ON e.category_id = c.category_id;

CREATE OR REPLACE VIEW vw_monthly_expense_summary AS
SELECT
    TO_CHAR(e.expense_date, 'YYYY-MM') AS expense_month,
    COUNT(*)                           AS transaction_count,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'EXPENSE' THEN e.amount ELSE 0 END) AS gross_spending,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN ABS(e.amount) ELSE 0 END) AS total_refunds,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END) AS net_spending
FROM expenses e
GROUP BY TO_CHAR(e.expense_date, 'YYYY-MM');

CREATE OR REPLACE VIEW vw_category_monthly_spending AS
SELECT
    TO_CHAR(e.expense_date, 'YYYY-MM') AS expense_month,
    c.category_name,
    COUNT(*)                           AS transaction_count,
    SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END) AS net_spending
FROM expenses e
INNER JOIN categories c ON e.category_id = c.category_id
GROUP BY TO_CHAR(e.expense_date, 'YYYY-MM'), c.category_name;

CREATE OR REPLACE VIEW vw_monthly_budget_health AS
WITH monthly_income AS (
    SELECT
        TO_CHAR(income_date, 'YYYY-MM') AS income_month,
        SUM(amount) AS total_income
    FROM income
    GROUP BY TO_CHAR(income_date, 'YYYY-MM')
),
overall_budgets AS (
    SELECT
        budget_month,
        budget_limit,
        breach_flag,
        breach_amount
    FROM budgets
    WHERE category_id IS NULL
)
SELECT
    COALESCE(m.expense_month, b.budget_month, i.income_month) AS report_month,
    NVL(i.total_income, 0)                                    AS total_income,
    NVL(m.net_spending, 0)                                    AS net_spending,
    NVL(i.total_income, 0) - NVL(m.net_spending, 0)           AS remaining_balance,
    NVL(b.budget_limit, 0)                                    AS monthly_budget,
    CASE
        WHEN NVL(b.budget_limit, 0) > 0
        THEN ROUND((NVL(m.net_spending, 0) / b.budget_limit) * 100, 2)
        ELSE 0
    END                                                       AS budget_utilization_pct,
    CASE
        WHEN NVL(b.budget_limit, 0) > 0 AND NVL(m.net_spending, 0) > b.budget_limit
        THEN 'BREACHED'
        ELSE 'OK'
    END                                                       AS budget_status
FROM vw_monthly_expense_summary m
FULL OUTER JOIN overall_budgets b ON m.expense_month = b.budget_month
FULL OUTER JOIN monthly_income i ON COALESCE(m.expense_month, b.budget_month) = i.income_month;
