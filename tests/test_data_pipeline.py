from pathlib import Path
import pandas as pd
from backend.preprocessing.data_cleaner import DataCleaner
from backend.preprocessing.data_validator import DataValidator

ROOT = Path(__file__).resolve().parents[1]

def test_customer_data_exists():
    df = pd.read_csv(ROOT / "backend" / "data" / "raw" / "customers.csv")
    assert len(df) == 15
    assert "customer_id" in df.columns

def test_cleaner_removes_duplicates():
    df = pd.DataFrame({"value": [1, 1, 2]})
    cleaned, report = DataCleaner().clean_data(df)
    assert len(cleaned) == 2
    assert report["duplicates_removed"] == 1

def test_validator_counts_rows():
    df = pd.DataFrame({"a": [1, 2]})
    result = DataValidator().validate(df, "sample")
    assert result["total_rows"] == 2
