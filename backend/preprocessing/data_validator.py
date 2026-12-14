import json
from pathlib import Path
import pandas as pd

class DataValidator:
    def validate(self, df, dataset_name):
        return {
            "dataset": dataset_name,
            "total_rows": int(len(df)),
            "total_columns": int(len(df.columns)),
            "missing_values": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
            "column_types": {column: str(dtype) for column, dtype in df.dtypes.items()}
        }

if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    raw = base / "data" / "raw"
    reports = base / "data" / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    validator = DataValidator()
    all_reports = []
    for filename in ["customers.csv", "sales.csv", "support_tickets.csv", "employees.csv"]:
        df = pd.read_csv(raw / filename)
        report = validator.validate(df, filename)
        all_reports.append(report)
        print(f'{filename}: rows={report["total_rows"]}, missing={report["missing_values"]}, duplicates={report["duplicate_rows"]}')
    output = reports / "data_quality_report.json"
    output.write_text(json.dumps(all_reports, indent=4), encoding="utf-8")
    print("Data quality report generated:", output)
