"""Streamlit Frontend for Personal Expense Tracker & Budget Dashboard."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Ensure project root is on sys.path when executed via `streamlit run frontend/app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.analytics import (
    calculate_kpis,
    get_average_daily_expense,
    get_category_breakdown,
    get_highest_spending_category,
    get_monthly_comparison,
    get_monthly_trend,
    get_payment_method_breakdown,
)
from backend.budget_manager import BudgetManager
from backend.category_manager import PAYMENT_METHODS, STANDARD_CATEGORIES
from backend.data_cleaning import clean_expenses_dataframe
from backend.database import DatabaseManager
from backend.expense_manager import ExpenseManager, ValidationError
from backend.report_generator import (
    dataframe_to_csv_bytes,
    export_powerbi_datasets,
    generate_monthly_summary_report,
)

# ---------------------------------------------------------------------------
# Page Configuration & CSS Injection
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Personal Expense Tracker & Budget Dashboard",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

VIOLET_PALETTE = [
    "#8B5CF6",
    "#A855F7",
    "#C084FC",
    "#6366F1",
    "#EC4899",
    "#14B8A6",
    "#F59E0B",
    "#64748B",
]


def load_custom_css() -> None:
    css_path = Path(__file__).parent / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def get_services() -> tuple[DatabaseManager, ExpenseManager, BudgetManager]:
    db = DatabaseManager()
    exp_mgr = ExpenseManager(db)
    bud_mgr = BudgetManager(db, exp_mgr)
    return db, exp_mgr, bud_mgr


def format_inr(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.2f}"


def render_kpi_card(label: str, value: str, subtext: str = "", value_class: str = "") -> str:
    return (
        f'<div class="kpi-card">'
        f'  <div class="kpi-label">{label}</div>'
        f'  <div class="kpi-value {value_class}">{value}</div>'
        f'  <div class="kpi-subtext">{subtext}</div>'
        f"</div>"
    )


def render_progress_bar(pct: float, is_breached: bool) -> str:
    capped = min(max(pct, 0.0), 100.0)
    if is_breached:
        color = "#EF4444"
    elif pct >= 85.0:
        color = "#F59E0B"
    else:
        color = "linear-gradient(90deg, #8B5CF6, #A855F7)"
    return (
        f'<div class="progress-track">'
        f'  <div class="progress-fill" style="width:{capped:.1f}%; background:{color};"></div>'
        f"</div>"
    )


def style_plotly_chart(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(248, 250, 252, 0.85)",
        font=dict(family="Inter, sans-serif", color="#0F172A"),
        height=height,
        margin=dict(l=20, r=20, t=42, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def get_available_months(expenses_df: pd.DataFrame, budgets_df: pd.DataFrame, income_df: pd.DataFrame) -> List[str]:
    months = set()
    if not expenses_df.empty and "expense_month" in expenses_df.columns:
        months.update(expenses_df["expense_month"].dropna().unique().tolist())
    if not budgets_df.empty and "budget_month" in budgets_df.columns:
        months.update(budgets_df["budget_month"].dropna().unique().tolist())
    if not income_df.empty and "income_month" in income_df.columns:
        months.update(income_df["income_month"].dropna().unique().tolist())
    if not months:
        months.add(date.today().strftime("%Y-%m"))
    return sorted(months, reverse=True)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_dashboard_home(
    db: DatabaseManager,
    exp_mgr: ExpenseManager,
    bud_mgr: BudgetManager,
    selected_month: str,
) -> None:
    expenses_df = db.fetch_expenses()
    income_df = db.fetch_income()
    budgets_df = db.fetch_budgets()

    kpis = calculate_kpis(expenses_df, income_df, budgets_df, target_month=selected_month)
    budget_status = bud_mgr.calculate_budget_status(selected_month)

    # Budget Breach Alert Banner
    if budget_status["overall_breached"] or budget_status["breach_count"] > 0:
        msg_parts = []
        if budget_status["overall_breached"]:
            msg_parts.append(
                f"Overall budget exceeded by <b>{format_inr(budget_status['overall_exceeded_by'])}</b>"
            )
        cat_df = budget_status["category_budgets"]
        if not cat_df.empty:
            breached_cats = cat_df[cat_df["is_breached"]]
            for _, row in breached_cats.iterrows():
                msg_parts.append(f"{row['category']} over by <b>{format_inr(row['exceeded_by'])}</b>")
        st.markdown(
            f'<div class="breach-banner">⚠️ <b>Budget Alert ({selected_month}):</b> '
            + " &nbsp;|&nbsp; ".join(msg_parts)
            + "</div>",
            unsafe_allow_html=True,
        )
    elif budget_status["overall_limit"] > 0:
        st.markdown(
            f'<div class="ok-banner">✅ <b>Budget Health ({selected_month}):</b> '
            f'Within monthly limit ({budget_status["overall_utilization_pct"]:.1f}% utilized).</div>',
            unsafe_allow_html=True,
        )

    # 5 Core KPI Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(
            render_kpi_card(
                "Total Income",
                format_inr(kpis["total_income"]),
                f"Selected month: {selected_month}",
                "kpi-positive",
            ),
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            render_kpi_card(
                "Net Expenses",
                format_inr(kpis["total_expenses"]),
                f"Gross {format_inr(kpis['gross_expenses'])} − Refunds {format_inr(kpis['total_refunds'])}",
                "kpi-violet",
            ),
            unsafe_allow_html=True,
        )
    with c3:
        bal_cls = "kpi-positive" if kpis["remaining_balance"] >= 0 else "kpi-danger"
        st.markdown(
            render_kpi_card(
                "Remaining Balance",
                format_inr(kpis["remaining_balance"]),
                "Total Income − Net Expenses",
                bal_cls,
            ),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            render_kpi_card(
                "Monthly Budget",
                format_inr(kpis["monthly_budget"]),
                f"Transactions: {kpis['transaction_count']}",
            ),
            unsafe_allow_html=True,
        )
    with c5:
        util = kpis["budget_utilization_pct"]
        util_cls = "kpi-danger" if util > 100 else ("kpi-warning" if util >= 85 else "kpi-positive")
        st.markdown(
            render_kpi_card(
                "Budget Utilization",
                f"{util:.1f}%",
                "BREACHED" if util > 100 else "On Track",
                util_cls,
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Charts Row
    left_col, right_col = st.columns(2)
    with left_col:
        st.markdown('<div class="section-header">📊 Category-Wise Net Spending</div>', unsafe_allow_html=True)
        cat_df = get_category_breakdown(expenses_df, target_month=selected_month)
        if cat_df.empty:
            st.info(f"No expense records found for {selected_month}.")
        else:
            fig_pie = px.pie(
                cat_df[cat_df["net_spent"] > 0],
                names="category",
                values="net_spent",
                hole=0.52,
                color_discrete_sequence=VIOLET_PALETTE,
            )
            fig_pie.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(style_plotly_chart(fig_pie, height=350), use_container_width=True)

    with right_col:
        st.markdown('<div class="section-header">📈 Monthly Spending vs Income Trend</div>', unsafe_allow_html=True)
        trend_df = get_monthly_trend(expenses_df, income_df)
        if trend_df.empty:
            st.info("No monthly trend data available yet.")
        else:
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=trend_df["expense_month"],
                    y=trend_df["net_spending"],
                    mode="lines+markers",
                    name="Net Spending",
                    line=dict(color="#8B5CF6", width=3),
                    marker=dict(size=8),
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=trend_df["expense_month"],
                    y=trend_df["total_income"],
                    mode="lines+markers",
                    name="Income",
                    line=dict(color="#10B981", width=2.5, dash="dot"),
                    marker=dict(size=7),
                )
            )
            fig_trend.update_xaxes(title_text="Month")
            fig_trend.update_yaxes(title_text="Amount (₹)")
            st.plotly_chart(style_plotly_chart(fig_trend, height=350), use_container_width=True)

    # Recent Transactions Snapshot
    st.markdown(f'<div class="section-header">🧾 Recent Transactions ({selected_month})</div>', unsafe_allow_html=True)
    recent_df = expenses_df[expenses_df["expense_month"] == selected_month].head(8)
    if recent_df.empty:
        st.info("No transactions recorded for this month yet. Go to Add Expense to record one.")
    else:
        display_df = recent_df[
            ["expense_id", "expense_date", "category", "transaction_type", "payment_method", "description", "net_amount"]
        ].copy()
        display_df["expense_date"] = pd.to_datetime(display_df["expense_date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(display_df, use_container_width=True, hide_index=True)


def page_add_expense(db: DatabaseManager, exp_mgr: ExpenseManager) -> None:
    st.markdown('<div class="section-header">➕ Record Expense, Refund, or Income</div>', unsafe_allow_html=True)

    tab_add, tab_edit_del, tab_income = st.tabs(
        ["Add New Transaction", "Edit / Delete Transaction", "Add Income Entry"]
    )

    with tab_add:
        with st.form("add_expense_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                tx_date = st.date_input("Date", value=date.today())
                tx_type = st.selectbox("Transaction Type", ["EXPENSE", "REFUND"])
            with c2:
                amount = st.number_input("Amount (₹)", min_value=0.01, step=50.0, value=250.0, format="%.2f")
                category_choice = st.selectbox(
                    "Category",
                    ["Auto-Detect from Description"] + STANDARD_CATEGORIES,
                )
            with c3:
                payment_method = st.selectbox("Payment Method", PAYMENT_METHODS)
                description = st.text_input("Description", placeholder="e.g., Swiggy lunch, Metro recharge, Book refund")

            submitted = st.form_submit_button("Save Transaction", use_container_width=True)
            if submitted:
                try:
                    chosen_cat = None if category_choice == "Auto-Detect from Description" else category_choice
                    new_id = exp_mgr.add_expense(
                        expense_date=tx_date,
                        amount=amount,
                        category=chosen_cat,
                        payment_method=payment_method,
                        description=description,
                        transaction_type=tx_type,
                    )
                    st.success(f"Transaction #{new_id} saved successfully!")
                    st.rerun()
                except ValidationError as exc:
                    st.error(f"Validation error: {exc}")
                except Exception as exc:
                    st.error(f"Failed to save transaction: {exc}")

    with tab_edit_del:
        all_df = exp_mgr.get_expenses()
        if all_df.empty:
            st.info("No transactions available to edit or delete.")
        else:
            options = {
                f"#{int(r['expense_id'])} | {pd.to_datetime(r['expense_date']).strftime('%Y-%m-%d')} | {r['category']} | {format_inr(r['net_amount'])} | {r['description'][:35]}": int(
                    r["expense_id"]
                )
                for _, r in all_df.iterrows()
            }
            selected_label = st.selectbox("Select Transaction to Modify", list(options.keys()))
            selected_id = options[selected_label]
            record = exp_mgr.get_expense_by_id(selected_id)

            if record:
                with st.form("edit_expense_form"):
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        edit_date = st.date_input("Date", value=pd.to_datetime(record["expense_date"]).date())
                        edit_type = st.selectbox(
                            "Transaction Type",
                            ["EXPENSE", "REFUND"],
                            index=0 if record["transaction_type"] == "EXPENSE" else 1,
                        )
                    with ec2:
                        edit_amount = st.number_input(
                            "Amount (₹)", min_value=0.01, value=float(record["amount"]), step=50.0, format="%.2f"
                        )
                        cat_idx = (
                            STANDARD_CATEGORIES.index(record["category"])
                            if record["category"] in STANDARD_CATEGORIES
                            else 0
                        )
                        edit_cat = st.selectbox("Category", STANDARD_CATEGORIES, index=cat_idx)
                    with ec3:
                        pm_list = PAYMENT_METHODS if record["payment_method"] in PAYMENT_METHODS else PAYMENT_METHODS + [record["payment_method"]]
                        edit_pm = st.selectbox(
                            "Payment Method", pm_list, index=pm_list.index(record["payment_method"])
                        )
                        edit_desc = st.text_input("Description", value=str(record["description"]))

                    btn_col1, btn_col2 = st.columns(2)
                    update_btn = btn_col1.form_submit_button("Update Transaction", use_container_width=True)
                    delete_btn = btn_col2.form_submit_button("Delete Transaction", use_container_width=True)

                    if update_btn:
                        try:
                            ok = exp_mgr.update_expense(
                                expense_id=selected_id,
                                expense_date=edit_date,
                                amount=edit_amount,
                                category=edit_cat,
                                payment_method=edit_pm,
                                description=edit_desc,
                                transaction_type=edit_type,
                            )
                            if ok:
                                st.success(f"Transaction #{selected_id} updated.")
                                st.rerun()
                            else:
                                st.warning("Transaction could not be found.")
                        except Exception as exc:
                            st.error(f"Update failed: {exc}")

                    if delete_btn:
                        if exp_mgr.delete_expense(selected_id):
                            st.success(f"Transaction #{selected_id} deleted.")
                            st.rerun()
                        else:
                            st.warning("Transaction could not be deleted.")

    with tab_income:
        with st.form("add_income_form", clear_on_submit=True):
            ic1, ic2 = st.columns(2)
            with ic1:
                inc_date = st.date_input("Income Date", value=date.today())
                inc_source = st.text_input("Income Source", placeholder="e.g., Monthly Allowance, Freelance, Stipend")
            with ic2:
                inc_amount = st.number_input("Amount (₹)", min_value=1.0, value=5000.0, step=500.0, format="%.2f")
                inc_desc = st.text_input("Notes", placeholder="Optional description")

            inc_submit = st.form_submit_button("Add Income", use_container_width=True)
            if inc_submit:
                if not inc_source.strip():
                    st.error("Income source is required.")
                else:
                    inc_id = db.insert_income(
                        income_date=inc_date.strftime("%Y-%m-%d"),
                        source=inc_source,
                        amount=inc_amount,
                        description=inc_desc or "Income entry",
                    )
                    st.success(f"Income entry #{inc_id} added!")
                    st.rerun()


def page_budget_management(db: DatabaseManager, bud_mgr: BudgetManager, selected_month: str) -> None:
    st.markdown(f'<div class="section-header">🎯 Budget Management ({selected_month})</div>', unsafe_allow_html=True)

    col_form, col_check = st.columns([2, 1])
    with col_form:
        with st.form("set_budget_form"):
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                b_month = st.text_input("Month (YYYY-MM)", value=selected_month)
            with fc2:
                b_scope = st.selectbox("Budget Scope", ["OVERALL"] + STANDARD_CATEGORIES)
            with fc3:
                b_limit = st.number_input("Monthly Limit (₹)", min_value=100.0, value=5000.0, step=500.0, format="%.2f")

            if st.form_submit_button("Save / Update Budget", use_container_width=True):
                try:
                    bud_mgr.set_budget(
                        budget_month=b_month,
                        budget_limit=b_limit,
                        category=None if b_scope == "OVERALL" else b_scope,
                    )
                    st.success(f"Saved {b_scope} budget for {b_month} at {format_inr(b_limit)}.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not save budget: {exc}")

    with col_check:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.write("**PL/SQL Breach Verification**")
        st.caption(
            "Runs `sp_check_monthly_budget` in Oracle SQL (or Python reconciliation in Demo mode) to flag budget breaches."
        )
        if st.button("Run Budget Breach Check", use_container_width=True):
            breaches, status_msg = bud_mgr.detect_budget_breaches(selected_month)
            if breaches > 0:
                st.error(status_msg)
            else:
                st.success(status_msg)
        st.markdown("</div>", unsafe_allow_html=True)

    # Overall Monthly Budget Progress
    status = bud_mgr.calculate_budget_status(selected_month)
    st.markdown("### Overall Monthly Budget")
    if status["overall_limit"] <= 0:
        st.warning(f"No overall monthly budget configured for {selected_month}.")
    else:
        st.markdown(
            f'<div class="section-card">'
            f'  <div style="display:flex; justify-content:space-between; font-weight:600;">'
            f'    <span>Spent: {format_inr(status["total_net_spent"])} / {format_inr(status["overall_limit"])}</span>'
            f'    <span>{status["overall_utilization_pct"]:.1f}%</span>'
            f"  </div>"
            f'  {render_progress_bar(status["overall_utilization_pct"], status["overall_breached"])}'
            f'  <div class="kpi-subtext">Remaining: {format_inr(status["overall_remaining"])}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        if status["overall_breached"]:
            st.error(
                f"Budget Exceeded Warning: Overall spending for {selected_month} is over limit by "
                f"{format_inr(status['overall_exceeded_by'])}!"
            )

    # Category-wise Budgets
    st.markdown("### Category-Wise Budgets")
    cat_df = status["category_budgets"]
    if cat_df.empty:
        st.info("No category-specific budgets set for this month yet.")
    else:
        cols = st.columns(2)
        for idx, row in cat_df.iterrows():
            with cols[idx % 2]:
                badge = "🔴 BREACHED" if row["is_breached"] else "🟢 OK"
                st.markdown(
                    f'<div class="section-card">'
                    f'  <div style="display:flex; justify-content:space-between; font-weight:700;">'
                    f'    <span>{row["category"]}</span>'
                    f'    <span>{badge} ({row["utilization_pct"]:.1f}%)</span>'
                    f"  </div>"
                    f'  {render_progress_bar(row["utilization_pct"], bool(row["is_breached"]))}'
                    f'  <div class="kpi-subtext">Spent {format_inr(row["net_spent"])} of {format_inr(row["budget_limit"])} '
                    f'  | Remaining: {format_inr(row["remaining_budget"])}</div>'
                    f"</div>",
                    unsafe_allow_html=True,
                )


def page_transaction_history(exp_mgr: ExpenseManager) -> None:
    st.markdown('<div class="section-header">📜 Transaction History</div>', unsafe_allow_html=True)

    all_df = exp_mgr.get_expenses()
    if all_df.empty:
        st.info("No transactions found.")
        return

    min_d = pd.to_datetime(all_df["expense_date"]).min().date()
    max_d = pd.to_datetime(all_df["expense_date"]).max().date()

    fc1, fc2, fc3, fc4 = st.columns([2, 2, 2, 1.5])
    with fc1:
        search_q = st.text_input("Search", placeholder="Search description, category, method...")
    with fc2:
        cat_filter = st.multiselect("Filter by Category", STANDARD_CATEGORIES, default=[])
    with fc3:
        date_range = st.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    with fc4:
        sort_opt = st.selectbox(
            "Sort By",
            [
                "Date (Newest First)",
                "Date (Oldest First)",
                "Amount (High to Low)",
                "Amount (Low to High)",
            ],
        )

    start_d = date_range[0] if isinstance(date_range, tuple) and len(date_range) >= 1 else min_d
    end_d = date_range[1] if isinstance(date_range, tuple) and len(date_range) == 2 else max_d

    filtered = exp_mgr.get_expenses(
        search_query=search_q,
        categories=cat_filter if cat_filter else None,
        start_date=start_d,
        end_date=end_d,
        sort_by=sort_opt,
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Matching Records", len(filtered))
    net_sum = float(filtered["net_amount"].sum()) if not filtered.empty else 0.0
    m2.metric("Filtered Net Total", format_inr(net_sum))
    refunds = (
        float(filtered.loc[filtered["transaction_type"] == "REFUND", "amount"].sum())
        if not filtered.empty
        else 0.0
    )
    m3.metric("Filtered Refunds", format_inr(refunds))

    if not filtered.empty:
        view_df = filtered[
            ["expense_id", "expense_date", "category", "transaction_type", "amount", "net_amount", "payment_method", "description"]
        ].copy()
        view_df["expense_date"] = pd.to_datetime(view_df["expense_date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(view_df, use_container_width=True, hide_index=True)

        # Quick Inline Delete / Edit Action
        with st.expander("Quick Delete Transaction from Filtered Results"):
            del_id = st.selectbox(
                "Select Expense ID to Delete",
                filtered["expense_id"].astype(int).tolist(),
            )
            if st.button("Confirm Delete Selected Record"):
                if exp_mgr.delete_expense(int(del_id)):
                    st.success(f"Deleted transaction #{del_id}.")
                    st.rerun()
    else:
        st.warning("No records match your current filters.")


def page_analytics(db: DatabaseManager, selected_month: str) -> None:
    st.markdown('<div class="section-header">📈 Financial Analytics & Insights</div>', unsafe_allow_html=True)

    expenses_df = db.fetch_expenses()
    income_df = db.fetch_income()
    if expenses_df.empty:
        st.info("Add expenses to view analytics.")
        return

    top_cat, top_amt = get_highest_spending_category(expenses_df, target_month=selected_month)
    avg_daily = get_average_daily_expense(expenses_df, target_month=selected_month)
    cat_df = get_category_breakdown(expenses_df, target_month=selected_month)
    pm_df = get_payment_method_breakdown(expenses_df, target_month=selected_month)

    a1, a2, a3 = st.columns(3)
    with a1:
        st.markdown(
            render_kpi_card("Highest Spending Category", top_cat, f"Net spent: {format_inr(top_amt)}", "kpi-violet"),
            unsafe_allow_html=True,
        )
    with a2:
        st.markdown(
            render_kpi_card("Average Daily Expense", format_inr(avg_daily), f"Calendar-day avg ({selected_month})"),
            unsafe_allow_html=True,
        )
    with a3:
        top_pm = pm_df.iloc[0]["payment_method"] if not pm_df.empty else "N/A"
        top_pm_amt = float(pm_df.iloc[0]["net_spent"]) if not pm_df.empty else 0.0
        st.markdown(
            render_kpi_card("Top Payment Method", str(top_pm), f"Volume: {format_inr(top_pm_amt)}", "kpi-positive"),
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Category-Wise Spending Breakdown**")
        if not cat_df.empty:
            fig_bar = px.bar(
                cat_df,
                x="net_spent",
                y="category",
                orientation="h",
                color="net_spent",
                color_continuous_scale=["#6D28D9", "#C084FC"],
                text_auto=".2s",
            )
            fig_bar.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
            st.plotly_chart(style_plotly_chart(fig_bar, height=360), use_container_width=True)

    with c2:
        st.markdown("**Monthly Expense Trend**")
        trend_df = get_monthly_trend(expenses_df, income_df)
        fig_line = px.area(
            trend_df,
            x="expense_month",
            y="net_spending",
            markers=True,
            color_discrete_sequence=["#8B5CF6"],
        )
        st.plotly_chart(style_plotly_chart(fig_line, height=360), use_container_width=True)

    # Monthly Comparison
    st.markdown("### Monthly Comparison")
    months = sorted(expenses_df["expense_month"].unique().tolist())
    if len(months) >= 2:
        mc1, mc2 = st.columns(2)
        month_a = mc1.selectbox("Baseline Month", months, index=max(0, len(months) - 2))
        month_b = mc2.selectbox("Comparison Month", months, index=len(months) - 1)
        comp_df = get_monthly_comparison(expenses_df, month_a, month_b)

        melted = comp_df.melt(
            id_vars=["category"],
            value_vars=[month_a, month_b],
            var_name="Month",
            value_name="Net Spent",
        )
        fig_comp = px.bar(
            melted,
            x="category",
            y="Net Spent",
            color="Month",
            barmode="group",
            color_discrete_sequence=["#6366F1", "#A855F7"],
        )
        st.plotly_chart(style_plotly_chart(fig_comp, height=340), use_container_width=True)
        st.dataframe(comp_df, use_container_width=True, hide_index=True)
    else:
        st.info("Record expenses across at least two months to compare monthly trends.")


def page_reports(db: DatabaseManager, exp_mgr: ExpenseManager, selected_month: str) -> None:
    st.markdown('<div class="section-header">📄 Reports, Exports & Data Quality</div>', unsafe_allow_html=True)

    expenses_df = db.fetch_expenses()
    income_df = db.fetch_income()
    budgets_df = db.fetch_budgets()

    r1, r2 = st.columns(2)

    with r1:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.subheader("1. Download Full Expense CSV")
        st.write("Exports all cleaned expense and refund transactions with normalized categories.")
        st.download_button(
            label="Download All Expenses (CSV)",
            data=dataframe_to_csv_bytes(expenses_df),
            file_name="expenses_all.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.subheader("3. Export Filtered Transactions")
        filter_cats = st.multiselect("Categories for Export", STANDARD_CATEGORIES, default=STANDARD_CATEGORIES)
        filtered_exp = exp_mgr.get_expenses(categories=filter_cats)
        st.caption(f"{len(filtered_exp)} transactions ready for export.")
        st.download_button(
            label="Download Filtered Transactions (CSV)",
            data=dataframe_to_csv_bytes(filtered_exp),
            file_name="expenses_filtered.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with r2:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.subheader(f"2. Monthly Financial Summary ({selected_month})")
        summary_df = generate_monthly_summary_report(expenses_df, income_df, budgets_df, selected_month)
        st.dataframe(summary_df, use_container_width=True, hide_index=True, height=260)
        st.download_button(
            label=f"Download {selected_month} Summary (CSV)",
            data=dataframe_to_csv_bytes(summary_df),
            file_name=f"monthly_summary_{selected_month}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("4. Microsoft Power BI Star-Schema Dataset & Data Quality Audit")
    col_pbi, col_dq = st.columns(2)
    with col_pbi:
        if st.button("Export Power BI Dataset to exports/powerbi/", use_container_width=True):
            export_dir = PROJECT_ROOT / "exports" / "powerbi"
            paths = export_powerbi_datasets(expenses_df, income_df, budgets_df, export_dir)
            st.success(f"Exported {len(paths)} Power BI CSV files to {export_dir}")
            for name, p in paths.items():
                st.caption(f"- `{name}`: {p.name}")
    with col_dq:
        if db.sample_expenses_path.exists():
            raw_source = pd.read_csv(db.sample_expenses_path)
            _, dq_summary = clean_expenses_dataframe(raw_source, deduplicate_content=True)
            st.json(dq_summary.to_dict())
    st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main Application Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    load_custom_css()
    db, exp_mgr, bud_mgr = get_services()

    expenses_df = db.fetch_expenses()
    income_df = db.fetch_income()
    budgets_df = db.fetch_budgets()
    months = get_available_months(expenses_df, budgets_df, income_df)

    # Sidebar Navigation
    with st.sidebar:
        st.markdown("### 💳 FinTrack Pro")
        mode_pill = "pill-oracle" if db.is_oracle_active() else "pill-demo"
        st.markdown(
            f'<span class="status-pill {mode_pill}">● {db.active_mode}</span>',
            unsafe_allow_html=True,
        )
        if db.last_error:
            st.caption(f"Note: {db.last_error}")

        st.markdown("---")
        nav_page = st.radio(
            "Navigation",
            [
                "Dashboard Home",
                "Add Expense",
                "Budget Management",
                "Transaction History",
                "Analytics",
                "Reports",
            ],
        )
        st.markdown("---")
        selected_month = st.selectbox("Active Month", months, index=0)

        if not db.is_oracle_active():
            if st.button("Reset Demo Data", use_container_width=True):
                db.reset_demo_data()
                st.success("Demo data reset to initial sample CSV.")
                st.rerun()

        st.markdown("---")
        st.caption("Categories Supported:")
        st.caption(" • ".join(STANDARD_CATEGORIES))

    # Top Brand Banner
    st.markdown(
        '<div class="brand-banner">'
        '  <h1 class="brand-title">Personal Expense Tracker & Budget Dashboard</h1>'
        '  <p class="brand-subtitle">Full-Stack Python, Pandas, Oracle SQL & PL/SQL Financial Intelligence Platform</p>'
        "</div>",
        unsafe_allow_html=True,
    )

    if nav_page == "Dashboard Home":
        page_dashboard_home(db, exp_mgr, bud_mgr, selected_month)
    elif nav_page == "Add Expense":
        page_add_expense(db, exp_mgr)
    elif nav_page == "Budget Management":
        page_budget_management(db, bud_mgr, selected_month)
    elif nav_page == "Transaction History":
        page_transaction_history(exp_mgr)
    elif nav_page == "Analytics":
        page_analytics(db, selected_month)
    elif nav_page == "Reports":
        page_reports(db, exp_mgr, selected_month)


if __name__ == "__main__":
    main()
