# Sales Analytics Dashboard — Project Report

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

## 4. Sample Snapshot (`data\sample_sales.csv`)
- **Total Revenue:** ₹130,747.00
- **Total Orders:** 187
- **Units Sold:** 922
- **Average Order Value:** ₹699.18
- **Average Discount:** 6.10%

## 5. Key Rule-Based Insights
- **Top revenue category:** Beverages generated INR 38,338.50 (29.3% of total revenue).
- **Leading region:** East leads with INR 34,156.00 across 58 orders.
- **Regional gap:** East outperforms North by 1.10x in total revenue.
- **Top product:** Cake (Desserts) leads with INR 13,489.50 and 95 units sold.
- **Peak vs. lowest month:** Revenue peaked in 2025-05 (INR 14,457.50) and was lowest in 2025-09 (INR 7,139.00).
- **Preferred payment method:** Online accounts for INR 36,786.00 (28.1% of revenue).
- **Order & discount baseline:** Average order value is INR 699.18 across 187 orders with a modest 6.1% average discount.

## 6. Verification
- `test_cleaning.py`: Verifies exact duplicate removal, multi-item order retention, protected column handling, range checks, and `sales` reconciliation.
- `test_analytics.py`: Verifies populated and empty DataFrame behavior across `analysis.py`, `visualizations.py`, and `insights.py`.
- `verify_upload_pipeline.py`: Verifies end-to-end CSV loading and preprocessing.
