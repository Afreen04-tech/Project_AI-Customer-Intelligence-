from pathlib import Path
import re

path = Path("backend/preprocessing/eda.py")
code = path.read_text(encoding="utf-8")

new_method = '''    def revenue_by_customer(self, sales):
        data = sales.copy()

        data["quantity"] = pd.to_numeric(
            data["quantity"], errors="coerce"
        ).fillna(0)

        data["unit_price"] = pd.to_numeric(
            data["unit_price"], errors="coerce"
        ).fillna(0)

        data["revenue"] = data["quantity"] * data["unit_price"]

        customer_revenue = (
            data.dropna(subset=["customer_id"])
            .groupby("customer_id")["revenue"]
            .sum()
            .nlargest(10)
            .sort_values()
        )

        fig, ax = plt.subplots(figsize=(10, 5))

        bars = ax.barh(
            customer_revenue.index.astype(str),
            customer_revenue.values,
            color=self.green,
            edgecolor=self.blue,
            linewidth=0.8
        )

        ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=9)
        ax.set_title("Top 10 Customers by Revenue")
        ax.set_xlabel("Revenue (INR)")
        ax.set_ylabel("Customer ID")
        ax.grid(axis="x", alpha=0.2)

        self.save_chart(fig, "04_revenue_by_customer.png")

'''

pattern = r'    def customer_age_distribution\(self, customers\):.*?(?=    def tenure_vs_spend)'
code, count1 = re.subn(pattern, lambda m: new_method, code, count=1, flags=re.S)

new_generate = '''    def generate_all(self, sales, customers, customer_analysis):
        self.monthly_revenue(sales)
        self.revenue_by_product(sales)
        self.churn_distribution(customers)
        self.revenue_by_customer(sales)
        self.tenure_vs_spend(customer_analysis)

        return [
            "01_monthly_revenue_trend.png",
            "02_revenue_by_product.png",
            "03_churn_distribution.png",
            "04_revenue_by_customer.png",
            "05_tenure_vs_total_spend.png",
        ]


'''

pattern2 = r'    def generate_all\(self, sales, customers, customer_analysis\):.*?(?=\ndef create_summary)'
code, count2 = re.subn(pattern2, lambda m: new_generate, code, count=1, flags=re.S)

if count1 != 1 or count2 != 1:
    raise SystemExit("Replacement failed. Original file was not changed.")

path.write_text(code, encoding="utf-8")
print("EDA chart code updated successfully.")

