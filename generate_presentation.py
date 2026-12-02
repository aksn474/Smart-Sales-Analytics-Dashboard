from pathlib import Path

import pandas as pd
from pptx import Presentation

from modules.analysis import run_all_analyses
from modules.data_cleaning import preprocess_data
from modules.insights import generate_business_insights


def _fallback_sales_df(row_count: int = 200) -> pd.DataFrame:
    dates = pd.date_range("2025-01-01", "2025-12-31", periods=row_count).strftime("%Y-%m-%d")
    categories = ["Food", "Beverages", "Desserts", "Snacks"]
    products = ["Burger", "Cold Coffee", "Brownie", "Fries"]
    regions = ["North", "South", "East", "West"]
    payments = ["UPI", "Cash", "Card", "Online"]

    df = pd.DataFrame(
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
    df["sales"] = (
        df["quantity"] * df["unit_price"] * (1.0 - df["discount"] / 100.0)
    ).round(2)
    return df


def build_presentation(
    sample_csv: str = "data/sample_sales.csv",
    output_pptx: str = "reports/presentation.pptx",
) -> Path:
    """Create a concise presentation deck summarizing the dashboard and sample metrics."""
    csv_path = Path(sample_csv)
    raw_df = pd.read_csv(csv_path) if csv_path.exists() else _fallback_sales_df()

    cleaned = preprocess_data(raw_df, missing_strategy="auto")["cleaned_data"]
    analysis = run_all_analyses(cleaned, top_n=5)
    kpis = analysis["kpis"]
    insights = generate_business_insights(analysis)

    prs = Presentation()
    bullet_layout = prs.slide_layouts[1]

    slides_spec = [
        (
            "Smart Sales Analytics Dashboard",
            [
                "Modular retail & restaurant sales analytics in Python and Streamlit",
                "Built with Pandas, NumPy, Plotly Express, and Streamlit (no ML)",
                "Supports custom CSV uploads, filtering, quality reports, and CSV export",
            ],
        ),
        (
            "10-Column Schema & Sales Formula",
            [
                "Columns: order_date, order_id, category, product, quantity, unit_price, discount, region, payment_method, sales",
                "Formula: sales = quantity * unit_price * (1 - discount / 100)",
                "Missing or mismatched sales values are reconciled automatically",
            ],
        ),
        (
            "Data Cleaning & Quality Controls",
            [
                "Removes exact duplicate rows while preserving multi-item order_id entries",
                "Protects order_id and order_date from synthetic imputation",
                "Enforces positive quantity, non-negative unit_price, and discount in 0-100",
            ],
        ),
        (
            "Modular Architecture",
            [
                "modules/data_cleaning.py: validation, deduplication, imputation, quality report",
                "modules/analysis.py: KPIs and category, region, product, monthly, payment summaries",
                "modules/visualizations.py & modules/insights.py: Plotly charts and rule insights",
            ],
        ),
        (
            "Sample Dataset KPI Snapshot",
            [
                f"Total Revenue: Rs. {kpis['total_revenue']:,.2f}",
                f"Total Orders: {kpis['total_orders']:,} | Units Sold: {kpis['units_sold']:,}",
                f"Average Order Value: Rs. {kpis['average_order_value']:,.2f} | Avg Discount: {kpis['average_discount']:.2f}%",
            ],
        ),
        (
            "Key Business Insights",
            [line.replace("**", "") for line in insights[:4]],
        ),
    ]

    for title_text, bullets in slides_spec:
        slide = prs.slides.add_slide(bullet_layout)
        slide.shapes.title.text = title_text
        tf = slide.shapes.placeholders[1].text_frame
        tf.clear()
        for idx, bullet in enumerate(bullets):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.text = bullet
            p.level = 0

    out_file = Path(output_pptx)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_file)
    return out_file


if __name__ == "__main__":
    saved = build_presentation()
    print(f"Saved presentation to {saved.resolve()}")