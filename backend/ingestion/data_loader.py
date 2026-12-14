import json
from pathlib import Path
import pandas as pd

class DataLoader:
    def __init__(self, data_path):
        self.data_path = Path(data_path)

    def load_csv(self, filename):
        return pd.read_csv(self.data_path / filename)

    def load_excel(self, filename):
        return pd.read_excel(self.data_path / filename)

    def load_json(self, filename):
        with open(self.data_path / filename, "r", encoding="utf-8") as file:
            return pd.DataFrame(json.load(file))

if __name__ == "__main__":
    raw = Path(__file__).resolve().parents[1] / "data" / "raw"
    loader = DataLoader(raw)
    for name, frame in [
        ("customers.csv", loader.load_csv("customers.csv")),
        ("employees.xlsx", loader.load_excel("employee_data.xlsx")),
        ("products.json", loader.load_json("products.json")),
    ]:
        print(f"{name}: {len(frame)} rows")
