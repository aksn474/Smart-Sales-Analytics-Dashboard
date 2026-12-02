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
