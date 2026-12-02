from pathlib import Path

import numpy as np
import pandas as pd


def generate_sample_sales_csv(
    output_path: str = "data/sample_sales.csv",
    num_rows: int = 300,
    seed: int = 42,
) -> Path:
    """Generate a reproducible sample sales CSV matching the 10-column schema."""
    rng = np.random.default_rng(seed)

    categories = ["Food", "Beverages", "Desserts", "Snacks"]
    products_by_category = {
        "Food": ["Burger", "Pizza", "Pasta", "Sandwich"],
        "Beverages": ["Coffee", "Cold Coffee", "Juice", "Tea"],
        "Desserts": ["Cake", "Ice Cream", "Brownie", "Pastry"],
        "Snacks": ["Fries", "Wrap", "Nachos", "Garlic Bread"],
    }
    regions = ["North", "South", "East", "West"]
    payment_methods = ["UPI", "Cash", "Card", "Online"]
    unit_prices = [60.0, 90.0, 120.0, 150.0, 180.0, 220.0, 250.0]
    discounts = [0.0, 0.0, 5.0, 10.0, 15.0]

    selected_categories = rng.choice(categories, size=num_rows)
    selected_products = [
        str(rng.choice(products_by_category[cat])) for cat in selected_categories
    ]
    quantities = rng.integers(1, 6, size=num_rows)
    selected_prices = rng.choice(unit_prices, size=num_rows)
    selected_discounts = rng.choice(discounts, size=num_rows)

    # Include some multi-item orders so order_id vs line-item behavior is realistic
    order_numbers = rng.integers(1, max(2, int(num_rows * 0.85) + 1), size=num_rows)
    order_ids = [f"ORD{num:04d}" for num in order_numbers]

    order_dates = pd.to_datetime(
        rng.choice(pd.date_range("2025-01-01", "2025-12-31"), size=num_rows)
    ).strftime("%Y-%m-%d")

    df = pd.DataFrame(
        {
            "order_date": order_dates,
            "order_id": order_ids,
            "category": selected_categories,
            "product": selected_products,
            "quantity": quantities,
            "unit_price": selected_prices,
            "discount": selected_discounts,
            "region": rng.choice(regions, size=num_rows),
            "payment_method": rng.choice(payment_methods, size=num_rows),
        }
    )

    df["sales"] = (
        df["quantity"]
        * df["unit_price"]
        * (1.0 - df["discount"] / 100.0)
    ).round(2)

    target_file = Path(output_path)
    target_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target_file, index=False)
    return target_file


if __name__ == "__main__":
    saved_path = generate_sample_sales_csv()
    print(f"Sample CSV created at: {saved_path.resolve()}")