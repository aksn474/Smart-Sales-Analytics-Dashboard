$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Path "data", "modules" -Force | Out-Null
New-Item -ItemType File -Path "data\.gitkeep" -Force | Out-Null

function Write-CleanFile([string]$RelPath, [string]$Content) {
    $fullPath = Join-Path (Get-Location).Path $RelPath
    $parent = Split-Path -Parent $fullPath
    if ($parent) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $Content.TrimStart("`r", "`n") | Out-File -FilePath $fullPath -Encoding utf8
    Write-Host "Wrote $RelPath" -ForegroundColor Green
}

Write-CleanFile "modules\data_cleaning.py" @'
import pandas as pd

REQUIRED_COLUMNS = [
    "order_date",
    "order_id",
    "category",
    "product",
    "quantity",
    "unit_price",
    "discount",
    "region",
    "payment_method",
    "sales",
]

PROTECTED_COLUMNS = {"order_id", "order_date"}


def detect_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    missing_count = df.isnull().sum()
    missing_percentage = (
        missing_count / len(df) * 100
        if len(df) > 0
        else missing_count.astype(float)
    )
    report = pd.DataFrame(
        {
            "Column": df.columns,
            "Missing Values": missing_count.values,
            "Missing Percentage": missing_percentage.round(2).values,
        }
    )
    return report.sort_values(by="Missing Values", ascending=False).reset_index(drop=True)


def remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    duplicate_mask = df.duplicated(keep="first")
    duplicates_df = df[duplicate_mask].copy()
    dedup_df = df[~duplicate_mask].copy()
    return dedup_df, duplicates_df


def handle_missing_values(df: pd.DataFrame, strategy: str = "auto") -> pd.DataFrame:
    cleaned_df = df.copy()
    if strategy == "drop":
        return cleaned_df.dropna().copy()

    for column in cleaned_df.columns:
        if column in PROTECTED_COLUMNS or cleaned_df[column].isnull().sum() == 0:
            continue

        fill_strategy = (
            ("median" if pd.api.types.is_numeric_dtype(cleaned_df[column]) else "mode")
            if strategy == "auto"
            else strategy
        )

        if fill_strategy == "median" and pd.api.types.is_numeric_dtype(cleaned_df[column]):
            median_val = cleaned_df[column].median()
            cleaned_df[column] = cleaned_df[column].fillna(
                median_val if pd.notna(median_val) else 0
            )
        else:
            mode_values = cleaned_df[column].mode(dropna=True)
            fill_val = mode_values.iloc[0] if not mode_values.empty else "Unknown"
            cleaned_df[column] = cleaned_df[column].fillna(fill_val)

    return cleaned_df


def validate_and_clean_data(df: pd.DataFrame) -> pd.DataFrame:
    valid_df = df.copy()
    valid_df["order_date"] = pd.to_datetime(valid_df["order_date"], errors="coerce")

    for col in ["quantity", "unit_price", "discount", "sales"]:
        valid_df[col] = pd.to_numeric(valid_df[col], errors="coerce")

    valid_df = valid_df.dropna(
        subset=[
            "order_date",
            "order_id",
            "category",
            "product",
            "quantity",
            "unit_price",
            "discount",
        ]
    )

    valid_df = valid_df[
        (valid_df["quantity"] > 0)
        & (valid_df["unit_price"] >= 0)
        & (valid_df["discount"].between(0, 100))
    ].copy()

    expected_sales = (
        valid_df["quantity"]
        * valid_df["unit_price"]
        * (1 - valid_df["discount"] / 100.0)
    ).round(2)

    missing_or_mismatch = (
        valid_df["sales"].isna()
        | ((valid_df["sales"] - expected_sales).abs() > 0.05)
    )
    valid_df.loc[missing_or_mismatch, "sales"] = expected_sales[missing_or_mismatch]
    valid_df["sales"] = valid_df["sales"].round(2)
    return valid_df.reset_index(drop=True)


def preprocess_data(df: pd.DataFrame, missing_strategy: str = "auto") -> dict:
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

    raw_df = df[REQUIRED_COLUMNS].copy()
    raw_rows = len(raw_df)

    raw_df["order_date"] = pd.to_datetime(raw_df["order_date"], errors="coerce")
    for col in ["quantity", "unit_price", "discount", "sales"]:
        raw_df[col] = pd.to_numeric(raw_df[col], errors="coerce")

    missing_report = detect_missing_values(raw_df)
    dedup_df, duplicates_df = remove_duplicates(raw_df)
    imputed_df = handle_missing_values(dedup_df, strategy=missing_strategy)
    cleaned_df = validate_and_clean_data(imputed_df)

    final_rows = len(cleaned_df)
    total_removed = raw_rows - final_rows
    other_dropped = max(0, total_removed - len(duplicates_df))

    before_revenue = round(float(raw_df["sales"].fillna(0).sum()), 2)
    after_revenue = round(float(cleaned_df["sales"].sum()), 2)

    quality_report = pd.DataFrame(
        [
            {
                "Metric": "Total Rows",
                "Before Cleaning": raw_rows,
                "After Cleaning": final_rows,
                "Change": final_rows - raw_rows,
            },
            {
                "Metric": "Exact Duplicate Rows Removed",
                "Before Cleaning": len(duplicates_df),
                "After Cleaning": 0,
                "Change": -len(duplicates_df),
            },
            {
                "Metric": "Total Missing Cells",
                "Before Cleaning": int(raw_df.isnull().sum().sum()),
                "After Cleaning": int(cleaned_df.isnull().sum().sum()),
                "Change": int(cleaned_df.isnull().sum().sum() - raw_df.isnull().sum().sum()),
            },
            {
                "Metric": "Rows Dropped (Invalid / Missing Key Fields)",
                "Before Cleaning": 0,
                "After Cleaning": other_dropped,
                "Change": -other_dropped,
            },
            {
                "Metric": "Total Revenue",
                "Before Cleaning": before_revenue,
                "After Cleaning": after_revenue,
                "Change": round(after_revenue - before_revenue, 2),
            },
        ]
    )

    return {
        "cleaned_data": cleaned_df,
        "missing_report": missing_report,
        "duplicates_df": duplicates_df,
        "quality_report": quality_report,
    }
'@

Write-CleanFile "modules\analysis.py" @'
import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "units_sold": 0,
            "average_order_value": 0.0,
            "average_discount": 0.0,
        }

    total_revenue = round(float(df["sales"].sum()), 2)
    total_orders = int(df["order_id"].nunique())
    units_sold = int(df["quantity"].sum())
    average_order_value = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0
    average_discount = round(float(df["discount"].mean()), 2)

    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "units_sold": units_sold,
        "average_order_value": average_order_value,
        "average_discount": average_discount,
    }


def summarize_by_category(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["category", "sales", "units_sold", "orders", "revenue_share_pct"]
        )

    summary = (
        df.groupby("category", as_index=False)
        .agg(
            sales=("sales", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = summary["sales"].sum()
    summary["sales"] = summary["sales"].round(2)
    summary["revenue_share_pct"] = (
        (summary["sales"] / total_sales * 100).round(2) if total_sales > 0 else 0.0
    )
    return summary


def summarize_by_region(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["region", "sales", "units_sold", "orders", "avg_order_value"]
        )

    summary = (
        df.groupby("region", as_index=False)
        .agg(
            sales=("sales", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales", ascending=False)
        .reset_index(drop=True)
    )
    summary["sales"] = summary["sales"].round(2)
    summary["avg_order_value"] = (
        (summary["sales"] / summary["orders"].replace(0, pd.NA))
        .fillna(0.0)
        .astype(float)
        .round(2)
    )
    return summary


def top_products_by_revenue(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["product", "category", "sales", "units_sold", "orders"])

    summary = (
        df.groupby(["product", "category"], as_index=False)
        .agg(
            sales=("sales", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    summary["sales"] = summary["sales"].round(2)
    return summary


def monthly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["month", "sales", "units_sold", "orders"])

    dates = pd.to_datetime(df["order_date"], errors="coerce")
    valid = df.assign(month=dates.dt.to_period("M").astype(str)).dropna(subset=["order_date"])

    trend = (
        valid.groupby("month", as_index=False)
        .agg(
            sales=("sales", "sum"),
            units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )
    trend["sales"] = trend["sales"].round(2)
    return trend


def summarize_by_payment_method(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["payment_method", "sales", "orders", "revenue_share_pct"])

    summary = (
        df.groupby("payment_method", as_index=False)
        .agg(sales=("sales", "sum"), orders=("order_id", "nunique"))
        .sort_values("sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = summary["sales"].sum()
    summary["sales"] = summary["sales"].round(2)
    summary["revenue_share_pct"] = (
        (summary["sales"] / total_sales * 100).round(2) if total_sales > 0 else 0.0
    )
    return summary


def run_all_analyses(df: pd.DataFrame, top_n: int = 10) -> dict:
    return {
        "kpis": compute_kpis(df),
        "by_category": summarize_by_category(df),
        "by_region": summarize_by_region(df),
        "top_products": top_products_by_revenue(df, top_n=top_n),
        "monthly_trend": monthly_revenue_trend(df),
        "by_payment": summarize_by_payment_method(df),
    }
'@

Write-CleanFile "modules\visualizations.py" @'
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _empty_figure(title: str, message: str = "No data available for current filters.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 14},
    )
    fig.update_layout(title=title, xaxis={"visible": False}, yaxis={"visible": False})
    return fig


def create_category_share_chart(category_df: pd.DataFrame) -> go.Figure:
    title = "Revenue Share by Category"
    if category_df.empty:
        return _empty_figure(title)
    fig = px.pie(category_df, names="category", values="sales", hole=0.45, title=title)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


def create_monthly_trend_chart(monthly_df: pd.DataFrame) -> go.Figure:
    title = "Monthly Revenue Trend"
    if monthly_df.empty:
        return _empty_figure(title)
    fig = px.line(
        monthly_df,
        x="month",
        y="sales",
        markers=True,
        title=title,
        labels={"month": "Month", "sales": "Revenue (INR)"},
    )
    fig.update_layout(xaxis_type="category")
    return fig


def create_region_bar_chart(region_df: pd.DataFrame) -> go.Figure:
    title = "Revenue by Region"
    if region_df.empty:
        return _empty_figure(title)
    fig = px.bar(
        region_df,
        x="region",
        y="sales",
        color="region",
        title=title,
        labels={"region": "Region", "sales": "Revenue (INR)"},
    )
    fig.update_layout(showlegend=False)
    return fig


def create_top_products_chart(products_df: pd.DataFrame) -> go.Figure:
    title = "Top Products by Revenue"
    if products_df.empty:
        return _empty_figure(title)
    ordered = products_df.sort_values("sales", ascending=True)
    hover_cols = [c for c in ["category", "units_sold", "orders"] if c in ordered.columns]
    return px.bar(
        ordered,
        x="sales",
        y="product",
        orientation="h",
        title=title,
        labels={"sales": "Revenue (INR)", "product": "Product"},
        hover_data=hover_cols,
    )


def create_payment_method_chart(payment_df: pd.DataFrame) -> go.Figure:
    title = "Revenue by Payment Method"
    if payment_df.empty:
        return _empty_figure(title)
    fig = px.bar(
        payment_df.sort_values("sales", ascending=False),
        x="payment_method",
        y="sales",
        color="payment_method",
        title=title,
        labels={"payment_method": "Payment Method", "sales": "Revenue (INR)"},
    )
    fig.update_layout(showlegend=False)
    return fig


def build_dashboard_charts(analysis_results: dict) -> dict[str, go.Figure]:
    return {
        "category_share": create_category_share_chart(
            analysis_results.get("by_category", pd.DataFrame())
        ),
        "monthly_trend": create_monthly_trend_chart(
            analysis_results.get("monthly_trend", pd.DataFrame())
        ),
        "region_revenue": create_region_bar_chart(
            analysis_results.get("by_region", pd.DataFrame())
        ),
        "top_products": create_top_products_chart(
            analysis_results.get("top_products", pd.DataFrame())
        ),
        "payment_method": create_payment_method_chart(
            analysis_results.get("by_payment", pd.DataFrame())
        ),
    }
'@

Write-CleanFile "modules\insights.py" @'
import pandas as pd


def generate_business_insights(analysis_results: dict) -> list[str]:
    insights: list[str] = []

    kpis = analysis_results.get("kpis", {})
    by_category = analysis_results.get("by_category", pd.DataFrame())
    by_region = analysis_results.get("by_region", pd.DataFrame())
    top_products = analysis_results.get("top_products", pd.DataFrame())
    monthly_trend = analysis_results.get("monthly_trend", pd.DataFrame())
    by_payment = analysis_results.get("by_payment", pd.DataFrame())

    total_revenue = float(kpis.get("total_revenue", 0.0))
    total_orders = int(kpis.get("total_orders", 0))
    aov = float(kpis.get("average_order_value", 0.0))
    avg_discount = float(kpis.get("average_discount", 0.0))

    if total_revenue <= 0 or total_orders == 0:
        return ["No sales activity found in the selected filter range."]

    if not by_category.empty:
        top_cat = by_category.iloc[0]
        cat_share = float(top_cat.get("revenue_share_pct", 0.0))
        insights.append(
            f"**Top revenue category:** {top_cat['category']} generated "
            f"INR {float(top_cat['sales']):,.2f} ({cat_share:.1f}% of total revenue)."
        )

    if not by_region.empty:
        top_reg = by_region.iloc[0]
        insights.append(
            f"**Leading region:** {top_reg['region']} leads with "
            f"INR {float(top_reg['sales']):,.2f} across {int(top_reg['orders']):,} orders."
        )
        if len(by_region) > 1:
            last_reg = by_region.iloc[-1]
            top_val = float(top_reg["sales"])
            last_val = float(last_reg["sales"])
            if last_val > 0:
                insights.append(
                    f"**Regional gap:** {top_reg['region']} outperforms "
                    f"{last_reg['region']} by {(top_val / last_val):.2f}x in total revenue."
                )

    if not top_products.empty:
        best_prod = top_products.iloc[0]
        prod_info = f" ({best_prod['category']})" if "category" in best_prod else ""
        insights.append(
            f"**Top product:** {best_prod['product']}{prod_info} leads with "
            f"INR {float(best_prod['sales']):,.2f} and {int(best_prod['units_sold']):,} units sold."
        )

    if not monthly_trend.empty and len(monthly_trend) >= 2:
        peak_row = monthly_trend.loc[monthly_trend["sales"].idxmax()]
        low_row = monthly_trend.loc[monthly_trend["sales"].idxmin()]
        insights.append(
            f"**Peak vs. lowest month:** Revenue peaked in {peak_row['month']} "
            f"(INR {float(peak_row['sales']):,.2f}) and was lowest in {low_row['month']} "
            f"(INR {float(low_row['sales']):,.2f})."
        )
    elif not monthly_trend.empty:
        only_row = monthly_trend.iloc[0]
        insights.append(
            f"**Single-month window:** All filtered sales occurred in {only_row['month']} "
            f"totaling INR {float(only_row['sales']):,.2f}."
        )

    if not by_payment.empty:
        top_pay = by_payment.iloc[0]
        pay_share = float(top_pay.get("revenue_share_pct", 0.0))
        insights.append(
            f"**Preferred payment method:** {top_pay['payment_method']} accounts for "
            f"INR {float(top_pay['sales']):,.2f} ({pay_share:.1f}% of revenue)."
        )

    if avg_discount >= 10.0:
        insights.append(
            f"**Promotional intensity:** Average discount is {avg_discount:.1f}% "
            f"with an average order value of INR {aov:,.2f}; review margin impact on discounted items."
        )
    else:
        insights.append(
            f"**Order & discount baseline:** Average order value is INR {aov:,.2f} "
            f"across {total_orders:,} orders with a modest {avg_discount:.1f}% average discount."
        )

    return insights
'@

Write-CleanFile "app.py" @'
from pathlib import Path

import pandas as pd
import streamlit as st

from modules.analysis import run_all_analyses
from modules.data_cleaning import preprocess_data
from modules.insights import generate_business_insights
from modules.visualizations import build_dashboard_charts

st.set_page_config(
    page_title="Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_default_dataset() -> tuple[pd.DataFrame, str]:
    sample_path = Path("data/sample_sales.csv")
    if sample_path.exists():
        return pd.read_csv(sample_path), "Using `data/sample_sales.csv`."

    row_count = 200
    dates = pd.date_range("2025-01-01", "2025-12-31", periods=row_count).strftime("%Y-%m-%d")
    categories = ["Food", "Beverages", "Desserts", "Snacks"]
    products = ["Burger", "Cold Coffee", "Brownie", "Fries"]
    regions = ["North", "South", "East", "West"]
    payments = ["UPI", "Cash", "Card", "Online"]

    fallback_df = pd.DataFrame(
        {
            "order_date": dates,
            "order_id": [f"ORD{i + 1:04d}" for i in range(row_count)],
            "category": [categories[i % len(categories)] for i in range(row_count)],
            "product": [products[i % len(products)] for i in range(row_count)],
            "quantity": [(i % 4) + 1 for i in range(row_count)],
            "unit_price": [120.0 + (i % 5) * 30.0 for i in range(row_count)],
            "discount": [float((i % 4) * 5) for i in range(row_count)],
            "region": [regions[i % len(regions)] for i in range(row_count)],
            "payment_method": [payments[i % len(payments)] for i in range(row_count)],
        }
    )
    fallback_df["sales"] = (
        fallback_df["quantity"]
        * fallback_df["unit_price"]
        * (1.0 - fallback_df["discount"] / 100.0)
    ).round(2)

    return (
        fallback_df,
        "Using built-in fallback dataset (run `generate_sample_data.py` to create `data/sample_sales.csv`).",
    )


st.title("Smart Sales Analytics Dashboard")
st.caption("Explore revenue, product performance, data quality, and sales trends.")

uploaded_file = st.sidebar.file_uploader("Upload your sales CSV", type=["csv"])

if uploaded_file is not None:
    try:
        raw_df = pd.read_csv(uploaded_file)
    except Exception as exc:
        st.error(f"Could not read this CSV: {exc}")
        st.stop()
else:
    raw_df, source_note = load_default_dataset()
    st.sidebar.info(source_note)


try:
    preprocessing_result = preprocess_data(raw_df, missing_strategy="auto")
except ValueError as exc:
    st.error(str(exc))
    st.info("Ensure your CSV includes all 10 required columns documented in README.md.")
    st.stop()

cleaned_df = preprocessing_result["cleaned_data"]
if cleaned_df.empty:
    st.error("No valid sales records remain after preprocessing.")
    st.stop()


with st.expander("Data Quality & Preprocessing Report"):
    st.subheader("Overall Data Quality")
    st.dataframe(preprocessing_result["quality_report"], use_container_width=True, hide_index=True)

    st.subheader("Missing Values Before Cleaning")
    st.dataframe(preprocessing_result["missing_report"], use_container_width=True, hide_index=True)

    st.subheader("Duplicate Records Detected")
    duplicates_df = preprocessing_result["duplicates_df"]
    if duplicates_df.empty:
        st.caption("No exact duplicate rows found.")
    else:
        st.dataframe(duplicates_df, use_container_width=True, hide_index=True)


st.sidebar.header("Dashboard Filters")

min_date = cleaned_df["order_date"].min().date()
max_date = cleaned_df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

category_options = sorted(cleaned_df["category"].unique())
region_options = sorted(cleaned_df["region"].unique())

selected_categories = st.sidebar.multiselect(
    "Product categories",
    options=category_options,
    default=category_options,
)

selected_regions = st.sidebar.multiselect(
    "Regions",
    options=region_options,
    default=region_options,
)

top_n = st.sidebar.slider("Top products shown", min_value=3, max_value=15, value=10)

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
elif isinstance(date_range, (tuple, list)) and len(date_range) == 1:
    start_date = end_date = date_range[0]
else:
    start_date, end_date = min_date, max_date

filtered_df = cleaned_df[
    cleaned_df["order_date"].dt.date.between(start_date, end_date)
    & cleaned_df["category"].isin(selected_categories)
    & cleaned_df["region"].isin(selected_regions)
].copy()

if filtered_df.empty:
    st.warning("No records match the selected filters. Adjust your date, category, or region filters.")
    st.stop()


analysis = run_all_analyses(filtered_df, top_n=top_n)
kpis = analysis["kpis"]
charts = build_dashboard_charts(analysis)
insights = generate_business_insights(analysis)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Revenue", f"INR {kpis['total_revenue']:,.2f}")
c2.metric("Total Orders", f"{kpis['total_orders']:,}")
c3.metric("Units Sold", f"{kpis['units_sold']:,}")
c4.metric("Average Order Value", f"INR {kpis['average_order_value']:,.2f}")

st.divider()

row1_left, row1_right = st.columns(2)
with row1_left:
    st.plotly_chart(charts["category_share"], use_container_width=True)
with row1_right:
    st.plotly_chart(charts["monthly_trend"], use_container_width=True)

row2_left, row2_right = st.columns(2)
with row2_left:
    st.plotly_chart(charts["region_revenue"], use_container_width=True)
with row2_right:
    st.plotly_chart(charts["top_products"], use_container_width=True)

st.plotly_chart(charts["payment_method"], use_container_width=True)


st.subheader("Key Insights")
for item in insights:
    st.markdown(f"- {item}")


with st.expander("View summary breakdowns"):
    st.markdown("**By Category**")
    st.dataframe(analysis["by_category"], use_container_width=True, hide_index=True)

    st.markdown("**By Region**")
    st.dataframe(analysis["by_region"], use_container_width=True, hide_index=True)

    st.markdown("**By Payment Method**")
    st.dataframe(analysis["by_payment"], use_container_width=True, hide_index=True)

with st.expander("View filtered data"):
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

st.download_button(
    "Download filtered sales data",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="filtered_sales.csv",
    mime="text/csv",
)
'@

Write-CleanFile "test_cleaning.py" @'
import pandas as pd

from modules.data_cleaning import (
    detect_missing_values,
    handle_missing_values,
    preprocess_data,
    remove_duplicates,
    validate_and_clean_data,
)


def test_duplicate_removal_and_multi_item_orders() -> None:
    df = pd.DataFrame(
        [
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Food",
                "product": "Burger",
                "quantity": 2,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 300.0,
            },
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Food",
                "product": "Burger",
                "quantity": 2,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 300.0,
            },
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Beverages",
                "product": "Cold Coffee",
                "quantity": 1,
                "unit_price": 100.0,
                "discount": 10.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 90.0,
            },
        ]
    )

    dedup_df, dup_df = remove_duplicates(df)
    assert len(dup_df) == 1
    assert len(dedup_df) == 2
    assert (dedup_df["order_id"] == "ORD100").sum() == 2


def test_missing_values_and_protected_columns() -> None:
    df = pd.DataFrame(
        [
            {
                "order_date": "2025-04-01",
                "order_id": "ORD201",
                "category": None,
                "product": "Pizza",
                "quantity": 1,
                "unit_price": 200.0,
                "discount": None,
                "region": "West",
                "payment_method": None,
                "sales": 200.0,
            },
            {
                "order_date": "2025-04-02",
                "order_id": None,
                "category": "Food",
                "product": "Pasta",
                "quantity": 1,
                "unit_price": 180.0,
                "discount": 0.0,
                "region": "South",
                "payment_method": "Cash",
                "sales": 180.0,
            },
        ]
    )

    missing_report = detect_missing_values(df)
    assert int(missing_report["Missing Values"].sum()) == 4

    imputed = handle_missing_values(df, strategy="auto")
    assert pd.isna(imputed.loc[1, "order_id"])
    assert pd.notna(imputed.loc[0, "category"])
    assert pd.notna(imputed.loc[0, "discount"])
    assert pd.notna(imputed.loc[0, "payment_method"])


def test_validation_and_sales_reconciliation() -> None:
    raw = pd.DataFrame(
        [
            {
                "order_date": "2025-05-01",
                "order_id": "ORD301",
                "category": "Food",
                "product": "Sandwich",
                "quantity": 2,
                "unit_price": 100.0,
                "discount": 10.0,
                "region": "East",
                "payment_method": "Card",
                "sales": 999.99,
            },
            {
                "order_date": "2025-05-02",
                "order_id": "ORD302",
                "category": "Snacks",
                "product": "Fries",
                "quantity": 0,
                "unit_price": 80.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 0.0,
            },
            {
                "order_date": "2025-05-03",
                "order_id": "ORD303",
                "category": "Desserts",
                "product": "Cake",
                "quantity": 1,
                "unit_price": 150.0,
                "discount": 120.0,
                "region": "South",
                "payment_method": "Online",
                "sales": 150.0,
            },
        ]
    )

    result = preprocess_data(raw, missing_strategy="auto")
    cleaned = result["cleaned_data"]
    assert len(cleaned) == 1
    assert cleaned.loc[0, "order_id"] == "ORD301"
    assert cleaned.loc[0, "sales"] == 180.0

    validated_direct = validate_and_clean_data(raw)
    assert len(validated_direct) == 1


if __name__ == "__main__":
    test_duplicate_removal_and_multi_item_orders()
    test_missing_values_and_protected_columns()
    test_validation_and_sales_reconciliation()
    print("All data cleaning tests passed!")
'@

Write-CleanFile "test_analytics.py" @'
import pandas as pd
import plotly.graph_objects as go

from modules.analysis import (
    compute_kpis,
    monthly_revenue_trend,
    run_all_analyses,
    summarize_by_category,
    summarize_by_payment_method,
    summarize_by_region,
    top_products_by_revenue,
)
from modules.insights import generate_business_insights
from modules.visualizations import build_dashboard_charts


def build_sample_cleaned_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "order_date": pd.Timestamp("2025-01-10"),
                "order_id": "ORD001",
                "category": "Food",
                "product": "Burger",
                "quantity": 2,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 300.0,
            },
            {
                "order_date": pd.Timestamp("2025-01-10"),
                "order_id": "ORD001",
                "category": "Beverages",
                "product": "Cold Coffee",
                "quantity": 1,
                "unit_price": 120.0,
                "discount": 10.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 108.0,
            },
            {
                "order_date": pd.Timestamp("2025-02-15"),
                "order_id": "ORD002",
                "category": "Desserts",
                "product": "Brownie",
                "quantity": 3,
                "unit_price": 100.0,
                "discount": 0.0,
                "region": "South",
                "payment_method": "Card",
                "sales": 300.0,
            },
        ]
    )


def test_populated_analytics_and_outputs() -> None:
    df = build_sample_cleaned_df()

    kpis = compute_kpis(df)
    assert kpis["total_revenue"] == 708.0
    assert kpis["total_orders"] == 2
    assert kpis["units_sold"] == 6
    assert kpis["average_order_value"] == 354.0

    cat_df = summarize_by_category(df)
    assert cat_df.iloc[0]["category"] == "Food"
    assert round(cat_df["revenue_share_pct"].sum(), 1) == 100.0

    reg_df = summarize_by_region(df)
    assert reg_df.iloc[0]["region"] == "North"
    assert reg_df.iloc[0]["sales"] == 408.0

    prod_df = top_products_by_revenue(df, top_n=2)
    assert len(prod_df) == 2

    trend_df = monthly_revenue_trend(df)
    assert list(trend_df["month"]) == ["2025-01", "2025-02"]

    pay_df = summarize_by_payment_method(df)
    assert pay_df.iloc[0]["payment_method"] == "UPI"

    full_results = run_all_analyses(df, top_n=3)
    charts = build_dashboard_charts(full_results)
    assert set(charts.keys()) == {
        "category_share",
        "monthly_trend",
        "region_revenue",
        "top_products",
        "payment_method",
    }
    for chart in charts.values():
        assert isinstance(chart, go.Figure)

    insights = generate_business_insights(full_results)
    assert len(insights) >= 4
    assert any("Food" in line for line in insights)


def test_empty_dataframe_safety() -> None:
    empty_df = pd.DataFrame(
        columns=[
            "order_date",
            "order_id",
            "category",
            "product",
            "quantity",
            "unit_price",
            "discount",
            "region",
            "payment_method",
            "sales",
        ]
    )

    empty_results = run_all_analyses(empty_df, top_n=5)
    assert empty_results["kpis"]["total_revenue"] == 0.0
    assert empty_results["kpis"]["total_orders"] == 0

    charts = build_dashboard_charts(empty_results)
    for chart in charts.values():
        assert isinstance(chart, go.Figure)

    insights = generate_business_insights(empty_results)
    assert len(insights) == 1
    assert "No sales activity" in insights[0]


if __name__ == "__main__":
    test_populated_analytics_and_outputs()
    test_empty_dataframe_safety()
    print("All analytics, visualization, and insight tests passed!")
'@

Write-CleanFile "README.md" @'
# Smart Sales Analytics Dashboard

A modular Retail & Restaurant Sales Analytics Dashboard built with Python, Streamlit, Pandas, NumPy, and Plotly Express without machine learning.

## 10-Column Dataset Schema
- order_date, order_id, category, product, quantity, unit_price, discount, region, payment_method, sales

## Sales Formula
sales = quantity * unit_price * (1 - discount / 100)

## Commands
1. pip install -r requirements.txt
2. powershell -ExecutionPolicy Bypass -File .\verify_project.ps1
3. streamlit run app.py
'@

Write-Host "`nRunning verify_project.ps1..." -ForegroundColor Cyan
powershell -ExecutionPolicy Bypass -File .\verify_project.ps1