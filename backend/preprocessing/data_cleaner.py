import pandas as pd

class DataCleaner:
    def clean_data(self, df):
        cleaned = df.copy()
        initial_rows = len(cleaned)
        cleaned = cleaned.drop_duplicates()
        for column in cleaned.columns:
            if cleaned[column].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[column]):
                    median = cleaned[column].median()
                    cleaned[column] = cleaned[column].fillna(median if pd.notna(median) else 0)
                else:
                    cleaned[column] = cleaned[column].fillna("Unknown")
        report = {
            "initial_rows": int(initial_rows),
            "cleaned_rows": int(len(cleaned)),
            "duplicates_removed": int(initial_rows - len(cleaned)),
            "missing_values_after_cleaning": int(cleaned.isna().sum().sum())
        }
        return cleaned, report

if __name__ == "__main__":
    from pathlib import Path
    raw = Path(__file__).resolve().parents[1] / "data" / "raw"
    customers = pd.read_csv(raw / "customers.csv")
    cleaned, report = DataCleaner().clean_data(customers)
    print("Data cleaning completed")
    print(report)
    print(cleaned.head())
