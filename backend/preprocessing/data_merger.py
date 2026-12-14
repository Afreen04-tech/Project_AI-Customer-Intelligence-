from pathlib import Path
import pandas as pd

def build_customer_360(raw_path, processed_path):
    customers = pd.read_csv(raw_path / "customers.csv")
    sales = pd.read_csv(raw_path / "sales.csv")
    tickets = pd.read_csv(raw_path / "support_tickets.csv")
    sales["revenue"] = sales["quantity"] * sales["unit_price"]
    sales_summary = sales.groupby("customer_id").agg(
        total_transactions=("transaction_id", "count"),
        total_quantity=("quantity", "sum"),
        total_revenue=("revenue", "sum")
    ).reset_index()
    ticket_summary = tickets.groupby("customer_id").agg(
        total_tickets=("ticket_id", "count"),
        high_priority_tickets=("priority", lambda values: (values == "High").sum())
    ).reset_index()
    merged = customers.merge(sales_summary, on="customer_id", how="left")
    merged = merged.merge(ticket_summary, on="customer_id", how="left")
    fill_columns = ["total_transactions", "total_quantity", "total_revenue", "total_tickets", "high_priority_tickets"]
    merged[fill_columns] = merged[fill_columns].fillna(0)
    processed_path.mkdir(parents=True, exist_ok=True)
    output = processed_path / "customer_360.csv"
    merged.to_csv(output, index=False)
    return merged, output

if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    data, output = build_customer_360(base / "data" / "raw", base / "data" / "processed")
    print("Customer 360 dataset created")
    print("Total customers:", len(data))
    print("Saved:", output)
