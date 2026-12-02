from pathlib import Path

from modules.analysis import run_all_analyses
from modules.data_cleaning import preprocess_data
from modules.insights import generate_business_insights


def create_report_deliverables(
    sample_csv: str = "data/sample_sales.csv",
    reports_dir: str = "reports",
) -> Path:
    """Create reports/.gitkeep and write a Markdown project report from sample or fallback data."""
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    gitkeep_path = out_dir / ".gitkeep"
    gitkeep_path.touch(exist_ok=True)

    csv_file = Path(sample_csv)
    if csv_file.exists():
        import pandas as pd

        raw_df = pd.read_csv(csv_file)
        source_label = str(csv_file)
    else:
        from app import load_default_dataset

        raw_df, source_label = load_default_dataset()

    cleaned = preprocess_data(raw_df, missing_strategy="auto")["cleaned_data"]
    analysis = run_all_analyses(cleaned, top_n=5)
    kpis = analysis["kpis"]
    insights = generate_business_insights(analysis)

    insights_md = "\n".join(f"- {item}" for item in insights)
    report_content = f"""# Sales Analytics Dashboard — Project Report

## 1. Executive Summary
This project delivers a modular Retail & Restaurant Sales Analytics Dashboard built with **Python**, **Pandas**, **NumPy**, **Plotly Express**, and **Streamlit**. All data cleaning, KPI aggregation, charting, and insight generation are deterministic and rule-based without machine learning.

## 2. System Architecture
- `app.py`: Streamlit interface, sidebar upload and filters, KPI cards, chart layout, insight display, and filtered CSV download.
- `modules/data_cleaning.py`: Enforces the 10-column schema, removes exact duplicates while preserving multi-item orders (`order_id`), imputes non-protected missing fields, validates ranges, and reconciles `sales`.
- `modules/analysis.py`: Computes KPIs (`total_revenue`, `total_orders`, `units_sold`, `average_order_value`, `average_discount`) and category, region, top-product, monthly, and payment-method summaries.
- `modules/visualizations.py`: Builds Plotly Express figures with empty-filter fallbacks.
- `modules/insights.py`: Produces deterministic business observations from aggregated tables.

## 3. Dataset & Formula
- **Schema (10 columns):** `order_date`, `order_id`, `category`, `product`, `quantity`, `unit_price`, `discount`, `region`, `payment_method`, `sales`.
- **Sales formula:** `sales = quantity * unit_price * (1 - discount / 100)`.

## 4. Sample Snapshot (`{source_label}`)
- **Total Revenue:** ₹{kpis['total_revenue']:,.2f}
- **Total Orders:** {kpis['total_orders']:,}
- **Units Sold:** {kpis['units_sold']:,}
- **Average Order Value:** ₹{kpis['average_order_value']:,.2f}
- **Average Discount:** {kpis['average_discount']:.2f}%

## 5. Key Rule-Based Insights
{insights_md}

## 6. Verification
- `test_cleaning.py`: Verifies exact duplicate removal, multi-item order retention, protected column handling, range checks, and `sales` reconciliation.
- `test_analytics.py`: Verifies populated and empty DataFrame behavior across `analysis.py`, `visualizations.py`, and `insights.py`.
- `verify_upload_pipeline.py`: Verifies end-to-end CSV loading and preprocessing.
"""

    report_path = out_dir / "project_report.md"
    report_path.write_text(report_content.strip() + "\n", encoding="utf-8")
    return report_path


if __name__ == "__main__":
    written = create_report_deliverables()
    print(f"Generated {written.resolve()}")