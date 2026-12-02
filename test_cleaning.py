import pandas as pd

from modules.data_cleaning import (
    detect_missing_values,
    handle_missing_values,
    preprocess_data,
    remove_duplicates,
    validate_and_clean_data,
)


def test_duplicate_removal_and_multi_item_orders() -> None:
    df = pd.DataFrame(
        [
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Food",
                "product": "Burger",
                "quantity": 2,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 300.0,
            },
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Food",
                "product": "Burger",
                "quantity": 2,
                "unit_price": 150.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 300.0,
            },
            {
                "order_date": "2025-03-10",
                "order_id": "ORD100",
                "category": "Beverages",
                "product": "Cold Coffee",
                "quantity": 1,
                "unit_price": 100.0,
                "discount": 10.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 90.0,
            },
        ]
    )

    dedup_df, dup_df = remove_duplicates(df)
    assert len(dup_df) == 1
    assert len(dedup_df) == 2
    assert (dedup_df["order_id"] == "ORD100").sum() == 2


def test_missing_values_and_protected_columns() -> None:
    df = pd.DataFrame(
        [
            {
                "order_date": "2025-04-01",
                "order_id": "ORD201",
                "category": None,
                "product": "Pizza",
                "quantity": 1,
                "unit_price": 200.0,
                "discount": None,
                "region": "West",
                "payment_method": None,
                "sales": 200.0,
            },
            {
                "order_date": "2025-04-02",
                "order_id": None,
                "category": "Food",
                "product": "Pasta",
                "quantity": 1,
                "unit_price": 180.0,
                "discount": 0.0,
                "region": "South",
                "payment_method": "Cash",
                "sales": 180.0,
            },
        ]
    )

    missing_report = detect_missing_values(df)
    assert int(missing_report["Missing Values"].sum()) == 4

    imputed = handle_missing_values(df, strategy="auto")
    assert pd.isna(imputed.loc[1, "order_id"])
    assert pd.notna(imputed.loc[0, "category"])
    assert pd.notna(imputed.loc[0, "discount"])
    assert pd.notna(imputed.loc[0, "payment_method"])


def test_validation_and_sales_reconciliation() -> None:
    raw = pd.DataFrame(
        [
            {
                "order_date": "2025-05-01",
                "order_id": "ORD301",
                "category": "Food",
                "product": "Sandwich",
                "quantity": 2,
                "unit_price": 100.0,
                "discount": 10.0,
                "region": "East",
                "payment_method": "Card",
                "sales": 999.99,
            },
            {
                "order_date": "2025-05-02",
                "order_id": "ORD302",
                "category": "Snacks",
                "product": "Fries",
                "quantity": 0,
                "unit_price": 80.0,
                "discount": 0.0,
                "region": "North",
                "payment_method": "UPI",
                "sales": 0.0,
            },
            {
                "order_date": "2025-05-03",
                "order_id": "ORD303",
                "category": "Desserts",
                "product": "Cake",
                "quantity": 1,
                "unit_price": 150.0,
                "discount": 120.0,
                "region": "South",
                "payment_method": "Online",
                "sales": 150.0,
            },
        ]
    )

    result = preprocess_data(raw, missing_strategy="auto")
    cleaned = result["cleaned_data"]
    assert len(cleaned) == 1
    assert cleaned.loc[0, "order_id"] == "ORD301"
    assert cleaned.loc[0, "sales"] == 180.0

    validated_direct = validate_and_clean_data(raw)
    assert len(validated_direct) == 1


if __name__ == "__main__":
    test_duplicate_removal_and_multi_item_orders()
    test_missing_values_and_protected_columns()
    test_validation_and_sales_reconciliation()
    print("All data cleaning tests passed!")
