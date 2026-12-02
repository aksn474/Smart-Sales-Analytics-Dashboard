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
