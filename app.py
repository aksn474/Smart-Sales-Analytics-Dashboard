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
    """Load data/sample_sales.csv if present; otherwise build a deterministic fallback."""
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
    st.dataframe(preprocessing_result["quality_report"], width="stretch", hide_index=True)

    st.subheader("Missing Values Before Cleaning")
    st.dataframe(preprocessing_result["missing_report"], width="stretch", hide_index=True)

    st.subheader("Duplicate Records Detected")
    duplicates_df = preprocessing_result["duplicates_df"]
    if duplicates_df.empty:
        st.caption("No exact duplicate rows found.")
    else:
        st.dataframe(duplicates_df, width="stretch", hide_index=True)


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
    st.plotly_chart(charts["category_share"], width="stretch")
with row1_right:
    st.plotly_chart(charts["monthly_trend"], width="stretch")

row2_left, row2_right = st.columns(2)
with row2_left:
    st.plotly_chart(charts["region_revenue"], width="stretch")
with row2_right:
    st.plotly_chart(charts["top_products"], width="stretch")

st.plotly_chart(charts["payment_method"], width="stretch")


st.subheader("Key Insights")
for item in insights:
    st.markdown(f"- {item}")


with st.expander("View summary breakdowns"):
    st.markdown("**By Category**")
    st.dataframe(analysis["by_category"], width="stretch", hide_index=True)

    st.markdown("**By Region**")
    st.dataframe(analysis["by_region"], width="stretch", hide_index=True)

    st.markdown("**By Payment Method**")
    st.dataframe(analysis["by_payment"], width="stretch", hide_index=True)

with st.expander("View filtered data"):
    st.dataframe(filtered_df, width="stretch", hide_index=True)

st.download_button(
    "Download filtered sales data",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="filtered_sales.csv",
    mime="text/csv",
)