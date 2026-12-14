# Power BI DAX Measures & Data Model Specification

## 1. Star-Schema Data Model

Export Power BI-ready tables directly from the **Reports** page in the Streamlit app (or via `backend/report_generator.py: export_powerbi_datasets`), generating:
- `fact_expenses.csv` (Transactions fact table)
- `fact_income.csv` (Income fact table)
- `fact_budgets.csv` (Monthly & category budgets fact table)
- `dim_categories.csv` (Category dimension table)


Also create a calculated **Date Dimension (`DimDate`)** in Power BI using DAX:

```dax
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2026, 1, 1 ), DATE ( 2026, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "MonthNumber", MONTH ( [Date] ),
    "MonthYear", FORMAT ( [Date], "YYYY-MM" ),
    "MonthLabel", FORMAT ( [Date], "MMM YYYY" ),
    "DayOfMonth", DAY ( [Date] )
)
```

### Table Relationships
| From Table | From Column | To Table | To Column | Cardinality | Cross Filter |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `fact_expenses` | `category_id` | `dim_categories` | `category_id` | Many-to-One (`*:1`) | Single |
| `fact_budgets` | `category_id` | `dim_categories` | `category_id` | Many-to-One (`*:1`) | Single |
| `fact_expenses` | `expense_date` | `DimDate` | `Date` | Many-to-One (`*:1`) | Single |
| `fact_income` | `income_date` | `DimDate` | `Date` | Many-to-One (`*:1`) | Single |

---

## 2. Core DAX Measures

Create a dedicated `_Measures` table in Power BI and add the following DAX measures:

### Total Monthly Spending (Net of Refunds)
```dax
Total Monthly Spending =
SUM ( fact_expenses[net_amount] )
```

### Gross Expenses & Total Refunds
```dax
Gross Expenses =
CALCULATE (
    SUM ( fact_expenses[amount] ),
    fact_expenses[transaction_type] = "EXPENSE"
)

Total Refunds =
CALCULATE (
    SUM ( fact_expenses[amount] ),
    fact_expenses[transaction_type] = "REFUND"
)
```

### Total Income
```dax
Total Income =
SUM ( fact_income[amount] )
```

### Remaining Balance
```dax
Remaining Balance =
[Total Income] - [Total Monthly Spending]
```

### Monthly Budget (Overall Scope)
```dax
Monthly Budget =
CALCULATE (
    SUM ( fact_budgets[budget_limit] ),
    fact_budgets[category] = "OVERALL",
    TREATAS ( VALUES ( DimDate[MonthYear] ), fact_budgets[budget_month] )
)
```

### Category Budget
```dax
Category Budget =
CALCULATE (
    SUM ( fact_budgets[budget_limit] ),
    fact_budgets[category] <> "OVERALL",
    TREATAS ( VALUES ( DimDate[MonthYear] ), fact_budgets[budget_month] )
)
```

### Budget Utilization (%)
```dax
Budget Utilization % =
DIVIDE ( [Total Monthly Spending], [Monthly Budget], 0 )
```

### Remaining Budget
```dax
Remaining Budget =
[Monthly Budget] - [Total Monthly Spending]
```

### Budget Breach Indicator
```dax
Budget Breach Indicator =
IF (
    [Monthly Budget] > 0 && [Total Monthly Spending] > [Monthly Budget],
    "BREACHED (Over by " & FORMAT ( [Total Monthly Spending] - [Monthly Budget], "#,##0" ) & ")",
    "WITHIN BUDGET"
)
```

### Budget Breach Color Code (for Conditional Formatting)
```dax
Budget Status Color =
IF (
    [Monthly Budget] > 0 && [Total Monthly Spending] > [Monthly Budget],
    "#EF4444",
    IF ( [Budget Utilization %] >= 0.85, "#F59E0B", "#10B981" )
)
```

### Average Daily Expense
```dax
Average Daily Expense =
DIVIDE (
    [Total Monthly Spending],
    DISTINCTCOUNT ( DimDate[Date] ),
    0
)
```

### Month-over-Month (MoM) Spending Change %
```dax
Previous Month Spending =
CALCULATE (
    [Total Monthly Spending],
    PREVIOUSMONTH ( DimDate[Date] )
)

MoM Spending Change % =
DIVIDE (
    [Total Monthly Spending] - [Previous Month Spending],
    [Previous Month Spending],
    0
)
```
