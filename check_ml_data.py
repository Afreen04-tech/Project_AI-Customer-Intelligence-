import pandas as pd

df = pd.read_csv("backend/data/processed/customer_360.csv")

print("Missing values:")
print(df.isnull().sum())

print("\nChurn distribution:")
print(df["churn"].value_counts())

print("\nChurn percentage:")
print(df["churn"].value_counts(normalize=True) * 100)

print("\nRevenue statistics:")
print(df["total_revenue"].describe())
