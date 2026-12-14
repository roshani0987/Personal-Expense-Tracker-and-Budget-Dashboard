# Personal Expense Tracker & Budget Dashboard

A full-stack **Banking & Finance** web application built with **Python**, **Streamlit**, **Pandas**, **Plotly**, **Oracle SQL / PL/SQL (`python-oracledb`)**, and **Microsoft Power BI** specifications. Designed with a modern dark charcoal and violet financial UI, modular backend services, automated data cleaning, refund-aware net spending reconciliation, and PL/SQL budget breach detection.

---

## Key Features

- **Dashboard Home:** Real-time KPI cards (Total Income, Net Expenses with Gross − Refund breakdown, Remaining Balance, Monthly Budget, Budget Utilization %), breach alert banner, category donut chart, and monthly spending vs. income trend line.
- **Add / Edit / Delete Transactions:** Full CRUD support for both `EXPENSE` and `REFUND` transactions, plus income entries and keyword-based auto-categorisation.
- **8 Standard Expense Categories:** `Food`, `Shopping`, `Travel`, `Education`, `Healthcare`, `Entertainment`, `Bills`, `Other`.
- **Budget Management & Breach Detection:** Set overall monthly and category-wise budgets with color-coded progress bars and PL/SQL (`sp_check_monthly_budget`) breach detection.
- **Transaction History:** Live search, category multiselect, date-range filtering, sorting by amount/date, and quick deletion.
- **Analytics:** Highest spending category, average daily spending, payment method breakdown, and interactive month-over-month comparisons.
- **Reports & Power BI Export:** Download full or filtered CSVs, generate monthly financial summaries, inspect data-quality audit metrics, and export Power BI star-schema datasets (`fact_expenses.csv`, `fact_income.csv`, `fact_budgets.csv`, `dim_categories.csv`).
- **Dual Persistence Mode:** Connects to **Oracle Database** via `python-oracledb` with parameterized SQL queries and PL/SQL procedures, or runs seamlessly out-of-the-box in **CSV Demo Mode** when Oracle is not configured.

---

## Project Structure

```text
Personal-Expense-Tracker/
├── frontend/
│   ├── app.py                  # Streamlit multi-page dark-theme UI
│   └── style.css               # Custom dark charcoal & violet CSS
├── backend/
│   ├── __init__.py
│   ├── expense_manager.py      # Transaction validation, CRUD, filtering & sorting
│   ├── budget_manager.py       # Monthly & category budgets, utilization & breach logic
│   ├── category_manager.py     # Standard categories & keyword auto-categorisation
│   ├── data_cleaning.py        # Missing value handling, duplicate removal, refund normalization
│   ├── analytics.py            # Pandas KPIs, trends, comparisons & daily averages
│   ├── report_generator.py     # CSV downloads, monthly summary & Power BI export
│   └── database.py             # Oracle SQL (python-oracledb) & CSV Demo persistence
├── database/
│   ├── create_tables.sql       # Normalized Oracle tables, FKs, constraints & indexes
│   ├── insert_sample_data.sql  # Sample categories, income, budgets & expenses
│   ├── expense_queries.sql     # Parameterized CRUD, joins & aggregation queries
│   ├── views.sql               # Analytical SQL views for Power BI & reporting
│   └── budget_check.sql        # PL/SQL procedure sp_check_monthly_budget
├── data/
│   └── sample_expenses.csv     # Realistic sample dataset (expenses, refunds, uncategorised, month-end)
├── dashboard/
│   ├── dax_measures.md         # Power BI star-schema model & DAX formulas
│   └── powerbi_guide.md        # Step-by-step Power BI Desktop setup guide
├── reports/
│   ├── data_quality_report.md  # Data cleaning & CSV reconciliation audit
│   ├── insights_summary.md     # Monthly financial insights summary
│   └── test_cases.md           # Automated & manual test case documentation
├── tests/
│   ├── test_expenses.py        # CRUD, refund, cleaning & CSV reconciliation tests
│   └── test_budget.py          # Budget calculation & breach detection tests
├── .env.example                # Environment variable template (no hardcoded secrets)
├── .gitignore
├── pytest.ini
├── requirements.txt
├── README.md
└── LICENSE
```

---

## How to Run the Project (Step-by-Step)

### 1. Clone the Repository
```bash
git clone https://github.com/roshani0987/Personal-Expense-Tracker-and-Budget-Dashboard.git
cd Personal-Expense-Tracker-and-Budget-Dashboard
```

### 2. Create a Virtual Environment (Optional but Recommended)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment (CSV Demo Mode vs Oracle SQL)
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
By default, `USE_ORACLE=false` runs the application immediately in **CSV Demo Mode** using `data/sample_expenses.csv` with zero database setup required.

### 5. Run the Automated Tests
```bash
pytest -v
```
Expected result: all 9 tests in `tests/test_expenses.py` and `tests/test_budget.py` pass.

### 6. Launch the Streamlit Application
```bash
streamlit run frontend/app.py
```
Open your browser at `http://localhost:8501` to use the dashboard.

---

## Oracle SQL & PL/SQL Setup (Production Database Mode)

To connect the backend to an Oracle Database (Oracle XE / Oracle 21c+ / Autonomous DB):

1. Execute the SQL scripts in order inside SQL*Plus or Oracle SQL Developer:
   1. `database/create_tables.sql`
   2. `database/insert_sample_data.sql`
   3. `database/views.sql`
   4. `database/budget_check.sql`

2. Update `.env` with your Oracle credentials (never commit `.env` to GitHub):
   ```ini
   USE_ORACLE=true
   ORACLE_USER=your_oracle_username
   ORACLE_PASSWORD=your_oracle_password
   ORACLE_DSN=localhost:1521/XEPDB1
   ```

3. Restart the app:
   ```bash
   streamlit run frontend/app.py
   ```
   The sidebar status pill will switch from **CSV Demo Mode** to **Oracle SQL**, and the Budget Management breach check will invoke `sp_check_monthly_budget` directly in Oracle PL/SQL.

---

## Microsoft Power BI Dashboard Setup

Follow [dashboard/powerbi_guide.md](dashboard/powerbi_guide.md) and [dashboard/dax_measures.md](dashboard/dax_measures.md) to load either the exported star-schema CSVs (`Reports -> Export Power BI Dataset`) or the Oracle SQL views (`VW_EXPENSE_DETAILS`, `VW_MONTHLY_EXPENSE_SUMMARY`, `VW_CATEGORY_MONTHLY_SPENDING`, `VW_MONTHLY_BUDGET_HEALTH`) into Power BI Desktop.

---

## Reports & Documentation

- [Data Quality & Reconciliation Report](reports/data_quality_report.md)
- [Financial Insights Summary](reports/insights_summary.md)
- [Automated & Manual Test Cases](reports/test_cases.md)

---

## License

This project is licensed under the [MIT License](LICENSE).
