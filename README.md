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