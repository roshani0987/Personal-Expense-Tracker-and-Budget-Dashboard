-- ============================================================================
-- Personal Expense Tracker & Budget Dashboard
-- File: database/insert_sample_data.sql
-- Purpose: Seed categories, budgets, income, and sample expenses (with refunds)
-- ============================================================================

-- 1. Seed Standard Expense Categories
INSERT INTO categories (category_name, description) VALUES ('Food', 'Groceries, dining out, cafes, and snacks');
INSERT INTO categories (category_name, description) VALUES ('Shopping', 'Clothing, electronics, and online shopping');
INSERT INTO categories (category_name, description) VALUES ('Travel', 'Metro, cab rides, fuel, flights, and trips');
INSERT INTO categories (category_name, description) VALUES ('Education', 'Tuition, textbooks, courses, and stationery');
INSERT INTO categories (category_name, description) VALUES ('Healthcare', 'Pharmacy, doctor visits, and medical tests');
INSERT INTO categories (category_name, description) VALUES ('Entertainment', 'Movies, streaming subscriptions, and events');
INSERT INTO categories (category_name, description) VALUES ('Bills', 'Electricity, internet, mobile recharge, and rent');
INSERT INTO categories (category_name, description) VALUES ('Other', 'Miscellaneous and uncategorised expenses');

-- 2. Seed Monthly Income Records (Sep 2026 - Nov 2026)
INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-09-01', 'Monthly Allowance & Stipend', 28000.00, 'September monthly student stipend and allowance');

INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-09-18', 'Freelance Web Project', 6500.00, 'Frontend landing page freelance payout');

INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-10-01', 'Monthly Allowance & Stipend', 28000.00, 'October monthly student stipend and allowance');

INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-10-20', 'Coding Contest Prize', 5000.00, 'College hackathon second runner-up award');

INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-11-01', 'Monthly Allowance & Stipend', 30000.00, 'November monthly allowance');

INSERT INTO income (income_date, source, amount, description)
VALUES (DATE '2026-11-15', 'Tutoring Income', 4500.00, 'Python tutoring for 1st-year students');

-- 3. Seed Overall & Category Budgets
-- September 2026
INSERT INTO budgets (budget_month, category_id, budget_limit) VALUES ('2026-09', NULL, 24000.00);
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-09', category_id, 5500.00 FROM categories WHERE category_name = 'Food';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-09', category_id, 4500.00 FROM categories WHERE category_name = 'Shopping';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-09', category_id, 3000.00 FROM categories WHERE category_name = 'Travel';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-09', category_id, 5000.00 FROM categories WHERE category_name = 'Bills';

-- October 2026 (Shopping & Overall intentionally stressed/exceeded in sample data)
INSERT INTO budgets (budget_month, category_id, budget_limit) VALUES ('2026-10', NULL, 22000.00);
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-10', category_id, 5500.00 FROM categories WHERE category_name = 'Food';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-10', category_id, 4000.00 FROM categories WHERE category_name = 'Shopping';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-10', category_id, 3500.00 FROM categories WHERE category_name = 'Travel';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-10', category_id, 5500.00 FROM categories WHERE category_name = 'Bills';

-- November 2026
INSERT INTO budgets (budget_month, category_id, budget_limit) VALUES ('2026-11', NULL, 25000.00);
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-11', category_id, 6000.00 FROM categories WHERE category_name = 'Food';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-11', category_id, 4500.00 FROM categories WHERE category_name = 'Shopping';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-11', category_id, 3500.00 FROM categories WHERE category_name = 'Travel';
INSERT INTO budgets (budget_month, category_id, budget_limit)
SELECT '2026-11', category_id, 5500.00 FROM categories WHERE category_name = 'Bills';

-- 4. Seed Sample Expenses (including refunds and month-end boundary dates)
INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-09-02', 4200.00, 'EXPENSE', category_id, 'UPI', 'Hostel electricity and Wi-Fi bill' FROM categories WHERE category_name = 'Bills';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-09-05', 1450.00, 'EXPENSE', category_id, 'UPI', 'Weekly grocery and fruits' FROM categories WHERE category_name = 'Food';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-09-12', 3200.00, 'EXPENSE', category_id, 'Credit Card', 'Running shoes order' FROM categories WHERE category_name = 'Shopping';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-09-16', 1200.00, 'REFUND', category_id, 'Credit Card', 'Partial refund on returned shoes size mismatch' FROM categories WHERE category_name = 'Shopping';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-09-30', 980.00, 'EXPENSE', category_id, 'Debit Card', 'Month-end group dinner with classmates' FROM categories WHERE category_name = 'Food';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-10-01', 4600.00, 'EXPENSE', category_id, 'UPI', 'October hostel rent share and broadband' FROM categories WHERE category_name = 'Bills';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-10-14', 5800.00, 'EXPENSE', category_id, 'Credit Card', 'Festive shopping headphones and jacket' FROM categories WHERE category_name = 'Shopping';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-10-19', 900.00, 'REFUND', category_id, 'Credit Card', 'Cashback refund on electronics offer' FROM categories WHERE category_name = 'Shopping';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-10-31', 1250.00, 'EXPENSE', category_id, 'UPI', 'Month-end cab and metro pass renewal' FROM categories WHERE category_name = 'Travel';

INSERT INTO expenses (expense_date, amount, transaction_type, category_id, payment_method, description)
SELECT DATE '2026-11-30', 1100.00, 'EXPENSE', category_id, 'UPI', 'Month-end medical checkup and vitamins' FROM categories WHERE category_name = 'Healthcare';

COMMIT;
