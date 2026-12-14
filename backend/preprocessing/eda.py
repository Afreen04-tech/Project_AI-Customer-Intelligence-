
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "backend" / "data" / "raw"
REPORT_DIR = BASE_DIR / "backend" / "data" / "reports"
FIGURE_DIR = REPORT_DIR / "figures"


class DataLoader:
    """Load CSV, Excel and JSON datasets."""

    def __init__(self, data_dir=RAW_DIR):
        self.data_dir = Path(data_dir)

    def load_csv(self, filename):
        path = self.data_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        return pd.read_csv(path)

    def load_excel(self, filename):
        path = self.data_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        return pd.read_excel(path)

    def load_json(self, filename):
        path = self.data_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, list):
            return pd.DataFrame(data)

        if isinstance(data, dict):
            for key in ("data", "records", "products"):
                if key in data and isinstance(data[key], list):
                    return pd.DataFrame(data[key])
            return pd.DataFrame([data])

        raise ValueError(f"Unsupported JSON structure: {filename}")

    def load_all(self):
        return {
            "customers": self.load_csv("customers.csv"),
            "sales": self.load_csv("sales.csv"),
            "tickets": self.load_csv("support_tickets.csv"),
            "employees": self.load_csv("employees.csv"),
            "employee_excel": self.load_excel("employee_data.xlsx"),
            "products": self.load_json("products.json"),
        }


class DataCleaner:
    """Clean records and prepare customer-level analysis data."""

    def __init__(self):
        self.duplicate_counts = {}
        self.missing_before = {}
        self.missing_after = {}

    def clean_dataframe(self, name, df):
        df = df.copy()

        self.missing_before[name] = int(df.isnull().sum().sum())

        before = len(df)
        df = df.drop_duplicates()
        self.duplicate_counts[name] = before - len(df)

        for column in df.columns:
            if column in [
                "transaction_date",
                "last_purchase_date",
                "created_date"
            ]:
                df[column] = pd.to_datetime(
                    df[column], errors="coerce"
                )

        numeric_columns = {
            "customers": [
                "age", "monthly_income", "total_purchases", "churn"
            ],
            "sales": ["quantity", "unit_price"],
            "tickets": [],
            "employees": [],
            "employee_excel": [],
            "products": ["price", "stock"],
        }

        for column in numeric_columns.get(name, []):
            if column in df.columns:
                df[column] = pd.to_numeric(
                    df[column], errors="coerce"
                )

        self.missing_after[name] = int(df.isnull().sum().sum())

        return df

    def clean_all(self, datasets):
        cleaned = {}

        for name, df in datasets.items():
            cleaned[name] = self.clean_dataframe(name, df)

        return cleaned

    def build_customer_analysis(self, customers, sales, tickets):
        customers = customers.copy()
        sales = sales.copy()
        tickets = tickets.copy()

        required_customer_columns = {
            "customer_id", "age", "location", "churn"
        }
        required_sales_columns = {
            "customer_id", "quantity", "unit_price",
            "transaction_date", "product"
        }

        if not required_customer_columns.issubset(customers.columns):
            raise ValueError("Customers dataset is missing required columns.")

        if not required_sales_columns.issubset(sales.columns):
            raise ValueError("Sales dataset is missing required columns.")

        sales["revenue"] = (
            sales["quantity"].fillna(0)
            * sales["unit_price"].fillna(0)
        )

        sales["transaction_date"] = pd.to_datetime(
            sales["transaction_date"], errors="coerce"
        )

        sales_summary = sales.groupby("customer_id").agg(
            total_spend=("revenue", "sum"),
            transaction_count=("transaction_id", "count"),
            first_transaction=("transaction_date", "min"),
            latest_transaction=("transaction_date", "max"),
        ).reset_index()

        sales_summary["observed_tenure_days"] = (
            sales_summary["latest_transaction"]
            - sales_summary["first_transaction"]
        ).dt.days

        sales_summary["observed_tenure_days"] = (
            sales_summary["observed_tenure_days"].fillna(0)
        )

        if "customer_id" in tickets.columns:
            ticket_summary = tickets.groupby("customer_id").agg(
                total_tickets=("ticket_id", "count")
            ).reset_index()
        else:
            ticket_summary = pd.DataFrame(
                columns=["customer_id", "total_tickets"]
            )

        customer_analysis = customers.merge(
            sales_summary,
            on="customer_id",
            how="left"
        )

        customer_analysis = customer_analysis.merge(
            ticket_summary,
            on="customer_id",
            how="left",
            suffixes=("", "_from_tickets")
        )

        customer_analysis["total_spend"] = (
            customer_analysis["total_spend"].fillna(0)
        )
        customer_analysis["transaction_count"] = (
            customer_analysis["transaction_count"].fillna(0)
        )
        customer_analysis["observed_tenure_days"] = (
            customer_analysis["observed_tenure_days"].fillna(0)
        )
        customer_analysis["total_tickets"] = (
            customer_analysis["total_tickets"].fillna(0)
        )

        return customer_analysis


class ChartGenerator:
    """Generate five professional Matplotlib visualisations."""

    def __init__(self, output_dir=FIGURE_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.green = "#A7DCC5"
        self.blue = "#3457A5"
        self.navy = "#172B4D"
        self.grey = "#64748B"

        plt.rcParams.update({
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#D9E2EC",
            "axes.labelcolor": self.navy,
            "text.color": self.navy,
            "xtick.color": self.grey,
            "ytick.color": self.grey,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.titlesize": 14,
        })

    def save_chart(self, fig, filename):
        fig.tight_layout()
        fig.savefig(
            self.output_dir / filename,
            dpi=150,
            bbox_inches="tight",
            facecolor="white"
        )
        plt.close(fig)

    def monthly_revenue(self, sales):
        sales = sales.copy()

        sales["transaction_date"] = pd.to_datetime(
            sales["transaction_date"], errors="coerce"
        )

        sales["revenue"] = (
            sales["quantity"].fillna(0)
            * sales["unit_price"].fillna(0)
        )

        monthly = (
            sales.dropna(subset=["transaction_date"])
            .set_index("transaction_date")["revenue"]
            .resample("ME").sum()
        )

        fig, ax = plt.subplots(figsize=(10, 5))

        ax.plot(
            monthly.index,
            monthly.values,
            color=self.blue,
            marker="o",
            linewidth=2.8,
            markersize=7,
            label="Monthly Revenue"
        )

        ax.fill_between(
            monthly.index,
            monthly.values,
            color=self.green,
            alpha=0.35
        )

        ax.set_title("Monthly Revenue Trend")
        ax.set_xlabel("Month")
        ax.set_ylabel("Revenue (INR)")
        ax.legend(frameon=False)
        ax.grid(axis="y", alpha=0.2)

        self.save_chart(fig, "01_monthly_revenue_trend.png")

    def revenue_by_product(self, sales):
        sales = sales.copy()

        sales["revenue"] = (
            sales["quantity"].fillna(0)
            * sales["unit_price"].fillna(0)
        )

        product_revenue = (
            sales.groupby("product")["revenue"]
            .sum()
            .sort_values()
        )

        fig, ax = plt.subplots(figsize=(10, 5))

        bars = ax.barh(
            product_revenue.index.astype(str),
            product_revenue.values,
            color=self.green,
            edgecolor=self.blue,
            linewidth=0.8
        )

        ax.bar_label(bars, fmt="%.0f", padding=4, fontsize=9)

        ax.set_title("Revenue by Product")
        ax.set_xlabel("Revenue (INR)")
        ax.set_ylabel("Product")
        ax.grid(axis="x", alpha=0.2)

        self.save_chart(fig, "02_revenue_by_product.png")

    def churn_distribution(self, customers):
        counts = customers["churn"].value_counts().reindex(
            [0, 1], fill_value=0
        )

        fig, ax = plt.subplots(figsize=(8, 5))

        bars = ax.bar(
            ["Not Churned", "Churned"],
            counts.values,
            color=[self.green, self.blue],
            width=0.55
        )

        ax.bar_label(
            bars,
            padding=4,
            fontsize=11,
            fontweight="bold"
        )

        ax.set_title("Customer Churn Distribution")
        ax.set_xlabel("Customer Status")
        ax.set_ylabel("Number of Customers")
        ax.grid(axis="y", alpha=0.2)

        self.save_chart(fig, "03_churn_distribution.png")

    def revenue_by_customer(self, sales):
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

    def tenure_vs_spend(self, customer_analysis):
        data = customer_analysis.copy()

        data["observed_tenure_days"] = pd.to_numeric(
            data["observed_tenure_days"], errors="coerce"
        )

        data["total_spend"] = pd.to_numeric(
            data["total_spend"], errors="coerce"
        )

        data["churn"] = pd.to_numeric(
            data["churn"], errors="coerce"
        )

        data = data.dropna(
            subset=[
                "observed_tenure_days",
                "total_spend",
                "churn"
            ]
        )

        fig, ax = plt.subplots(figsize=(9, 5))

        for status, color, label in [
            (0, self.green, "Not Churned"),
            (1, self.blue, "Churned")
        ]:
            group = data[data["churn"] == status]

            ax.scatter(
                group["observed_tenure_days"],
                group["total_spend"],
                color=color,
                edgecolors=self.navy,
                s=75,
                alpha=0.85,
                label=label
            )

        ax.set_title("Observed Purchase Tenure vs Total Spend")
        ax.set_xlabel("Observed Purchase Tenure (Days)")
        ax.set_ylabel("Total Spend (INR)")
        ax.legend(frameon=False)
        ax.grid(alpha=0.2)

        self.save_chart(fig, "05_tenure_vs_total_spend.png")

    def generate_all(self, sales, customers, customer_analysis):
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



def create_summary(cleaner, datasets, customer_analysis, charts):
    """Create an exploratory data analysis summary report."""

    sales = datasets["sales"]
    customers = datasets["customers"]
    tickets = datasets["tickets"]

    report = {
        "project": "NexaOps AI",
        "report_type": "Exploratory Data Analysis",
        "datasets": {},
        "cleaning_summary": {
            "missing_values_before": cleaner.missing_before,
            "missing_values_after": cleaner.missing_after,
            "duplicates_removed": cleaner.duplicate_counts,
        },
        "customer_analysis": {
            "total_customers": int(len(customers)),
            "average_age": round(
                float(customers["age"].mean()), 2
            ),
            "churn_distribution": {
                str(key): int(value)
                for key, value in customers["churn"]
                .value_counts().sort_index().items()
            },
            "total_revenue": round(
                float(sales["revenue"].sum()), 2
            ),
            "average_customer_spend": round(
                float(customer_analysis["total_spend"].mean()), 2
            ),
        },
        "sales_analysis": {
            "total_transactions": int(len(sales)),
            "total_quantity": int(sales["quantity"].sum()),
            "average_unit_price": round(
                float(sales["unit_price"].mean()), 2
            ),
            "revenue_by_product": {
                str(key): round(float(value), 2)
                for key, value in sales.groupby("product")[
                    "revenue"
                ].sum().items()
            },
        },
        "support_analysis": {
            "total_tickets": int(len(tickets)),
            "priority_distribution": {
                str(key): int(value)
                for key, value in tickets["priority"]
                .value_counts().items()
            } if "priority" in tickets.columns else {},
        },
        "generated_charts": charts,
        "tenure_note": (
            "Observed purchase tenure is a proxy calculated from "
            "first transaction to latest transaction in the dataset. "
            "It is not actual signup tenure."
        ),
    }

    for name, df in datasets.items():
        report["datasets"][name] = {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": list(df.columns),
        }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "eda_summary.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, default=str)

    return report_path


def main():
    print("\n========== NEXAOPS AI: EDA PIPELINE ==========\n")

    loader = DataLoader()
    cleaner = DataCleaner()

    print("Step 1: Loading raw datasets...")

    raw_datasets = loader.load_all()

    for name, df in raw_datasets.items():
        print(f"{name}: {df.shape}")

    print("\nStep 2: Cleaning datasets...")

    datasets = cleaner.clean_all(raw_datasets)

    print("\nMissing values before cleaning:")
    print(cleaner.missing_before)

    print("\nMissing values after cleaning:")
    print(cleaner.missing_after)

    print("\nDuplicates removed:")
    print(cleaner.duplicate_counts)

    print("\nStep 3: Preparing customer-level analysis...")

    customer_analysis = cleaner.build_customer_analysis(
        datasets["customers"],
        datasets["sales"],
        datasets["tickets"]
    )

    datasets["sales"]["revenue"] = (
        datasets["sales"]["quantity"].fillna(0)
        * datasets["sales"]["unit_price"].fillna(0)
    )

    customer_analysis.to_csv(
        REPORT_DIR / "customer_analysis.csv",
        index=False
    )

    print("Customer analysis saved.")

    print("\nStep 4: Generating five charts...")

    chart_generator = ChartGenerator()

    charts = chart_generator.generate_all(
        datasets["sales"],
        datasets["customers"],
        customer_analysis
    )

    print("\nGenerated charts:")

    for chart in charts:
        print(f" - {chart}")

    print("\nStep 5: Creating EDA summary report...")

    report_path = create_summary(
        cleaner,
        datasets,
        customer_analysis,
        charts
    )

    print(f"\nEDA report saved: {report_path}")

    print("\n========== EDA COMPLETED SUCCESSFULLY ==========")


if __name__ == "__main__":
    main()


def regenerate_charts_from_documents(processed_dir):
    processed_dir = Path(processed_dir)

    loader = DataLoader()
    cleaner = DataCleaner()

    datasets = cleaner.clean_all(loader.load_all())

    original_sales = datasets["sales"].copy()
    tickets = datasets["tickets"]

    customer_file = BASE_DIR / "backend" / "data" / "processed" / "customer_360.csv"

    if not customer_file.exists():
        raise FileNotFoundError(
            f"Customer 360 dataset not found: {customer_file}"
        )

    customers = pd.read_csv(customer_file)

    required_columns = {
        "customer_id",
        "age",
        "churn",
        "total_revenue"
    }

    if not required_columns.issubset(customers.columns):
        raise ValueError("Customer 360 dataset is missing required columns.")

    customers = customers.drop_duplicates(
        subset=["customer_id"]
    ).copy()

    customer_analysis = cleaner.build_customer_analysis(
        customers,
        original_sales,
        tickets
    )

    document_customers = []
    seen_ids = set()
    seen_emails = set()

    for metadata_file in processed_dir.glob("*.json"):
        try:
            with metadata_file.open("r", encoding="utf-8") as file:
                metadata = json.load(file)

            if metadata.get("status") != "completed":
                continue

            for customer in metadata.get("customers", []):
                if not isinstance(customer, dict):
                    continue

                customer_id = str(
                    customer.get("customer_id") or ""
                ).strip().lower()

                email = str(
                    customer.get("email") or ""
                ).strip().lower()

                if (
                    (customer_id and customer_id in seen_ids)
                    or (email and email in seen_emails)
                ):
                    continue

                if customer_id:
                    seen_ids.add(customer_id)

                if email:
                    seen_emails.add(email)

                document_customers.append(customer)

        except (OSError, json.JSONDecodeError):
            continue

    document_sales = []

    for customer in document_customers:
        product = str(customer.get("product") or "").strip()
        amount_text = str(customer.get("amount") or "")
        amount_text = amount_text.replace(",", "").replace("?", "").strip()
        amount = pd.to_numeric(amount_text, errors="coerce")

        if not product or pd.isna(amount) or amount < 0:
            continue

        document_sales.append({
            "transaction_id": f"DOC-{customer.get('customer_id') or customer.get('email')}",
            "customer_id": customer.get("customer_id", ""),
            "product": product,
            "quantity": 1,
            "unit_price": float(amount),
            "transaction_date": pd.to_datetime(
                customer.get("date"),
                errors="coerce"
            )
        })

    if document_sales:
        combined_sales = pd.concat(
            [original_sales, pd.DataFrame(document_sales)],
            ignore_index=True
        )
    else:
        combined_sales = original_sales

    generator = ChartGenerator()

    return generator.generate_all(
        combined_sales,
        customers,
        customer_analysis
    )

