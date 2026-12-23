import pandas as pd

# 1. Extract (Read raw CSV)
df = pd.read_csv("data/raw_sales.csv")

# 2. Transform (Clean & standardize)
df["country"] = df["country"].astype(str).str.strip()
df["status"] = df["status"].astype(str).str.strip()
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

# Remove duplicates & invalid rows
df = df.drop_duplicates(subset=["order_id"])
df = df[df["status"] != "Cancelled"].dropna(subset=["amount"])

# Aggregate by country (SQL GROUP BY + SUM equivalent)
summary = (
    df.groupby("country", as_index=False)["amount"]
    .sum()
    .rename(columns={"amount": "total_amount"})
    .sort_values(by="total_amount", ascending=False)
)

# 3. Load (Save clean summary)
summary.to_csv("data/clean_sales_summary.csv", index=False)
print(summary)