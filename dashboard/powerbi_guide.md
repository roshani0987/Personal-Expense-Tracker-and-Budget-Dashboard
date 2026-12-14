# Microsoft Power BI Dashboard Setup Guide

> **Note:** This repository provides the complete Power BI-ready dataset exporter, star-schema data model, DAX measures, and visual layout specification. No `.pbix` binary file is bundled because Power BI Desktop is not installed in the current build environment.

## 1. Prepare the Data

1. Launch the Streamlit application (`streamlit run frontend/app.py`).
2. Navigate to **Reports** -> click **Export Power BI Star-Schema Dataset**, or run:
   ```python
   from pathlib import Path
   from backend.database import DatabaseManager
   from backend.report_generator import export_powerbi_datasets

   db = DatabaseManager()
   export_powerbi_datasets(db.fetch_expenses(), db.fetch_income(), db.fetch_budgets(), Path("exports/powerbi"))
   ```
3. Alternatively, connect Power BI Desktop directly to **Oracle Database** using `Get Data -> Oracle database` and import views:
   - `VW_EXPENSE_DETAILS`
   - `VW_MONTHLY_EXPENSE_SUMMARY`
   - `VW_CATEGORY_MONTHLY_SPENDING`
   - `VW_MONTHLY_BUDGET_HEALTH`

## 2. Build the Data Model
1. Open **Power BI Desktop** -> **Get Data -> Text/CSV** (if using CSV export) and load:
   - `fact_expenses.csv`
   - `fact_income.csv`
   - `fact_budgets.csv`
   - `dim_categories.csv`
2. Open **Model View** and verify/create the `DimDate` calculated table and relationships defined in [dax_measures.md](dax_measures.md).
3. Create a `_Measures` table (`Home -> Enter Data`) and paste each DAX measure from `dax_measures.md`.

## 3. Recommended Dark-Theme Canvas & Visual Layout
Match the application's dark violet financial aesthetic:
- **Canvas Background:** `#0B0D14` (charcoal black)
- **Card / Visual Background:** `#151926` with `1px` border `#2A2F45`
- **Primary Accent:** `#8B5CF6` (Violet) & `#A855F7` (Purple)

### Page 1: Executive Financial Overview
1. **Top KPI Card Row (5 Cards):**
   - `Total Income` (Currency format `₹#,##0`)
   - `Total Monthly Spending`
   - `Remaining Balance`
   - `Budget Utilization %` (Percentage format `0.0%`)
   - `Budget Breach Indicator` (Conditional background/text using `Budget Status Color`)
2. **Slicers (Top/Left Filter Pane):**
   - `DimDate[MonthYear]` (Dropdown or Tile Slicer)
   - `dim_categories[category_name]` (Multi-select list slicer)
   - `fact_expenses[payment_method]` (Slicer)
3. **Middle Row Visuals:**
   - **Category-wise Spending Pie / Donut Chart:** Legend = `dim_categories[category_name]`, Values = `[Total Monthly Spending]`. Enable drill-down to `fact_expenses[description]`.
   - **Monthly Spending Trend Line Chart:** X-axis = `DimDate[MonthLabel]`, Y-axis = `[Total Monthly Spending]` and `[Total Income]`.
4. **Bottom Row Visuals:**
   - **Budget vs Actual Clustered Bar Chart:** Y-axis = `dim_categories[category_name]`, Values = `[Category Budget]` and `[Total Monthly Spending]`.
   - **Detailed Transaction Matrix/Table:** Columns = `expense_date`, `category`, `transaction_type`, `payment_method`, `description`, `net_amount`.

## 4. Verification Checklist
- Select `2026-10` in the Month slicer: confirm **Total Monthly Spending** equals `₹23,850.00` (after `-₹900.00` refund) and **Budget Breach Indicator** displays **BREACHED** against the `₹22,000.00` monthly budget.
- Select `2026-09`: confirm **Total Monthly Spending** equals `₹12,890.00` (after `-₹1,200.00` refund) and status displays **WITHIN BUDGET**.
