import pandas as pd

REQUIRED_COLUMNS = [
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

PROTECTED_COLUMNS = {"order_id", "order_date"}


def detect_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    missing_count = df.isnull().sum()
    missing_percentage = (
        missing_count / len(df) * 100
        if len(df) > 0
        else missing_count.astype(float)
    )
    report = pd.DataFrame(
        {
            "Column": df.columns,
            "Missing Values": missing_count.values,
            "Missing Percentage": missing_percentage.round(2).values,
        }
    )
    return report.sort_values(by="Missing Values", ascending=False).reset_index(drop=True)


def remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    duplicate_mask = df.duplicated(keep="first")
    duplicates_df = df[duplicate_mask].copy()
    dedup_df = df[~duplicate_mask].copy()
    return dedup_df, duplicates_df


def handle_missing_values(df: pd.DataFrame, strategy: str = "auto") -> pd.DataFrame:
    cleaned_df = df.copy()
    if strategy == "drop":
        return cleaned_df.dropna().copy()

    for column in cleaned_df.columns:
        if column in PROTECTED_COLUMNS or cleaned_df[column].isnull().sum() == 0:
            continue

        fill_strategy = (
            ("median" if pd.api.types.is_numeric_dtype(cleaned_df[column]) else "mode")
            if strategy == "auto"
            else strategy
        )

        if fill_strategy == "median" and pd.api.types.is_numeric_dtype(cleaned_df[column]):
            median_val = cleaned_df[column].median()
            cleaned_df[column] = cleaned_df[column].fillna(
                median_val if pd.notna(median_val) else 0
            )
        else:
            mode_values = cleaned_df[column].mode(dropna=True)
            fill_val = mode_values.iloc[0] if not mode_values.empty else "Unknown"
            cleaned_df[column] = cleaned_df[column].fillna(fill_val)

    return cleaned_df


def validate_and_clean_data(df: pd.DataFrame) -> pd.DataFrame:
    valid_df = df.copy()
    valid_df["order_date"] = pd.to_datetime(valid_df["order_date"], errors="coerce")

    for col in ["quantity", "unit_price", "discount", "sales"]:
        valid_df[col] = pd.to_numeric(valid_df[col], errors="coerce")

    valid_df = valid_df.dropna(
        subset=[
            "order_date",
            "order_id",
            "category",
            "product",
            "quantity",
            "unit_price",
            "discount",
        ]
    )

    valid_df = valid_df[
        (valid_df["quantity"] > 0)
        & (valid_df["unit_price"] >= 0)
        & (valid_df["discount"].between(0, 100))
    ].copy()

    expected_sales = (
        valid_df["quantity"]
        * valid_df["unit_price"]
        * (1 - valid_df["discount"] / 100.0)
    ).round(2)

    missing_or_mismatch = (
        valid_df["sales"].isna()
        | ((valid_df["sales"] - expected_sales).abs() > 0.05)
    )
    valid_df.loc[missing_or_mismatch, "sales"] = expected_sales[missing_or_mismatch]
    valid_df["sales"] = valid_df["sales"].round(2)
    return valid_df.reset_index(drop=True)


def preprocess_data(df: pd.DataFrame, missing_strategy: str = "auto") -> dict:
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")

    raw_df = df[REQUIRED_COLUMNS].copy()
    raw_rows = len(raw_df)

    raw_df["order_date"] = pd.to_datetime(raw_df["order_date"], errors="coerce")
    for col in ["quantity", "unit_price", "discount", "sales"]:
        raw_df[col] = pd.to_numeric(raw_df[col], errors="coerce")

    missing_report = detect_missing_values(raw_df)
    dedup_df, duplicates_df = remove_duplicates(raw_df)
    imputed_df = handle_missing_values(dedup_df, strategy=missing_strategy)
    cleaned_df = validate_and_clean_data(imputed_df)

    final_rows = len(cleaned_df)
    total_removed = raw_rows - final_rows
    other_dropped = max(0, total_removed - len(duplicates_df))

    before_revenue = round(float(raw_df["sales"].fillna(0).sum()), 2)
    after_revenue = round(float(cleaned_df["sales"].sum()), 2)

    quality_report = pd.DataFrame(
        [
            {
                "Metric": "Total Rows",
                "Before Cleaning": raw_rows,
                "After Cleaning": final_rows,
                "Change": final_rows - raw_rows,
            },
            {
                "Metric": "Exact Duplicate Rows Removed",
                "Before Cleaning": len(duplicates_df),
                "After Cleaning": 0,
                "Change": -len(duplicates_df),
            },
            {
                "Metric": "Total Missing Cells",
                "Before Cleaning": int(raw_df.isnull().sum().sum()),
                "After Cleaning": int(cleaned_df.isnull().sum().sum()),
                "Change": int(cleaned_df.isnull().sum().sum() - raw_df.isnull().sum().sum()),
            },
            {
                "Metric": "Rows Dropped (Invalid / Missing Key Fields)",
                "Before Cleaning": 0,
                "After Cleaning": other_dropped,
                "Change": -other_dropped,
            },
            {
                "Metric": "Total Revenue",
                "Before Cleaning": before_revenue,
                "After Cleaning": after_revenue,
                "Change": round(after_revenue - before_revenue, 2),
            },
        ]
    )

    return {
        "cleaned_data": cleaned_df,
        "missing_report": missing_report,
        "duplicates_df": duplicates_df,
        "quality_report": quality_report,
    }
