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
                "quantity": 3,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 450.0,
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
    assert kpis["total_revenue"] == 858.0
    assert kpis["total_orders"] == 2
    assert kpis["units_sold"] == 7
    assert kpis["average_order_value"] == 429.0

    cat_df = summarize_by_category(df)
    assert cat_df.iloc[0]["category"] == "Food"
    assert round(cat_df["revenue_share_pct"].sum(), 1) == 100.0

    reg_df = summarize_by_region(df)
    assert reg_df.iloc[0]["region"] == "North"
    assert reg_df.iloc[0]["sales"] == 558.0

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