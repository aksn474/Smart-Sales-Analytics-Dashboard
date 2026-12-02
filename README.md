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
