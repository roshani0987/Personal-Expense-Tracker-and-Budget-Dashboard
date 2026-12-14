-- ============================================================================
-- Personal Expense Tracker & Budget Dashboard
-- File: database/budget_check.sql
-- Purpose: PL/SQL procedure to detect and flag monthly & category budget breaches
-- ============================================================================

CREATE OR REPLACE PROCEDURE sp_check_monthly_budget (
    p_budget_month   IN  VARCHAR2,
    
    p_breach_count   OUT NUMBER,
    p_status_message OUT VARCHAR2
) AS
    v_actual_spent   NUMBER(12, 2);
    v_exceeded_by    NUMBER(12, 2);
    v_scope_label    VARCHAR2(100);
    v_alert_msg      VARCHAR2(500);

    CURSOR c_budgets IS
        SELECT
            b.budget_id,
            b.budget_month,
            b.category_id,
            c.category_name,
            b.budget_limit
        FROM budgets b
        LEFT JOIN categories c ON b.category_id = c.category_id
        WHERE b.budget_month = p_budget_month;
BEGIN
    p_breach_count := 0;

    FOR rec IN c_budgets LOOP
        -- Calculate net spending accurately (expenses minus refunds)
        SELECT NVL(
            SUM(CASE WHEN UPPER(e.transaction_type) = 'REFUND' THEN -ABS(e.amount) ELSE e.amount END),
            0
        )
        INTO v_actual_spent
        FROM expenses e
        WHERE TO_CHAR(e.expense_date, 'YYYY-MM') = rec.budget_month
          AND (rec.category_id IS NULL OR e.category_id = rec.category_id);

        v_scope_label := NVL(rec.category_name, 'Overall Monthly Budget');

        IF v_actual_spent > rec.budget_limit THEN
            v_exceeded_by := v_actual_spent - rec.budget_limit;
            p_breach_count := p_breach_count + 1;

            UPDATE budgets
            SET breach_flag     = 'Y',
                breach_amount   = v_exceeded_by,
                last_checked_at = CURRENT_TIMESTAMP
            WHERE budget_id = rec.budget_id;

            v_alert_msg := 'BUDGET BREACH [' || rec.budget_month || ' - ' || v_scope_label ||
                           ']: Net spent ' || TO_CHAR(v_actual_spent, 'FM999999990.00') ||
                           ' exceeded limit ' || TO_CHAR(rec.budget_limit, 'FM999999990.00') ||
                           ' by ' || TO_CHAR(v_exceeded_by, 'FM999999990.00');

            INSERT INTO budget_alerts (
                budget_month, category_id, budget_limit, actual_spent, exceeded_by, alert_message
            ) VALUES (
                rec.budget_month, rec.category_id, rec.budget_limit, v_actual_spent, v_exceeded_by, v_alert_msg
            );
        ELSE
            UPDATE budgets
            SET breach_flag     = 'N',
                breach_amount   = 0,
                last_checked_at = CURRENT_TIMESTAMP
            WHERE budget_id = rec.budget_id;
        END IF;
    END LOOP;

    COMMIT;

    IF p_breach_count > 0 THEN
        p_status_message := 'WARNING: ' || p_breach_count || ' budget breach(es) detected for ' || p_budget_month;
    ELSE
        p_status_message := 'OK: All budgets within limits for ' || p_budget_month;
    END IF;

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        p_breach_count := -1;
        p_status_message := 'ERROR in sp_check_monthly_budget: ' || SQLERRM;
        RAISE;
END sp_check_monthly_budget;
/

-- Example execution block in SQL*Plus / SQL Developer:
-- SET SERVEROUTPUT ON;
-- DECLARE
--     v_breaches NUMBER;
--     v_msg      VARCHAR2(500);
-- BEGIN
--     sp_check_monthly_budget('2026-10', v_breaches, v_msg);
--     DBMS_OUTPUT.PUT_LINE('Breaches: ' || v_breaches || ' | ' || v_msg);
-- END;
-- /
