import pandas as pd

files = [
    "backend/data/processed/customer_360.csv",
    "backend/data/raw/customers.csv",
    "backend/data/raw/sales.csv",
    "backend/data/raw/support_tickets.csv"
]

for file in files:
    df = pd.read_csv(file)
    print("\nFILE:", file)
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())
    print(df.head(2).to_string(index=False))
