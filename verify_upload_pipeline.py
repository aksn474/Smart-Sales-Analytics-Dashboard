from pathlib import Path
import pandas as pd

from modules.data_cleaning import preprocess_data


def verify_csv(csv_path: str = "data/sample_sales.csv") -> None:
    """Simulate uploading a CSV file and verify preprocess_data passes cleanly."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {path.resolve()}. Run generate_sample_data.py first."
        )

    raw_df = pd.read_csv(path)
    result = preprocess_data(raw_df, missing_strategy="auto")

    cleaned_df = result["cleaned_data"]
    missing_report = result["missing_report"]
    duplicates_df = result["duplicates_df"]
    quality_report = result["quality_report"]

    assert not cleaned_df.empty, "Cleaned dataset is unexpectedly empty."
    assert int(cleaned_df.isnull().sum().sum()) == 0, "Nulls remain after cleaning."
    assert (cleaned_df["quantity"] > 0).all(), "Invalid quantity found."
    assert (cleaned_df["unit_price"] >= 0).all(), "Negative unit_price found."
    assert cleaned_df["discount"].between(0, 100).all(), "Discount out of 0-100 range."

    expected_sales = (
        cleaned_df["quantity"]
        * cleaned_df["unit_price"]
        * (1.0 - cleaned_df["discount"] / 100.0)
    ).round(2)
    assert (
        (cleaned_df["sales"] - expected_sales).abs() <= 0.05
    ).all(), "Sales formula mismatch detected."

    print(f"Verified '{path}' successfully ({len(cleaned_df)} valid rows).")
    print("\n--- DATA QUALITY REPORT ---")
    print(quality_report.to_string(index=False))
    print("\n--- MISSING VALUES REPORT ---")
    print(missing_report.to_string(index=False))
    print(f"\nExact duplicates removed: {len(duplicates_df)}")


if __name__ == "__main__":
    verify_csv()