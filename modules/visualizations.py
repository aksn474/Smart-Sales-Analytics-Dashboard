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
