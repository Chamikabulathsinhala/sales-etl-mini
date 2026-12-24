import logging
import sqlite3
import pandas as pd # CSV read karanna, clean karanna, group karanna use karanawa.

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

CSV_PATH = "data/raw_sales.csv"
OUT_CSV_PATH = "data/clean_sales_summary.csv"
DB_PATH = "data/sales.db"


def main() -> None:
    conn = None
    try:
        logging.info("Reading raw sales CSV from %s", CSV_PATH)
        df = pd.read_csv(CSV_PATH)

        df["country"] = df["country"].astype(str).str.strip()
        df["status"] = df["status"].astype(str).str.strip()
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

        df = df.drop_duplicates(subset=["order_id"])
        df = df[df["status"] != "Cancelled"].dropna(subset=["amount"])

        summary = (
            df.groupby("country", as_index=False)["amount"]
            .sum()
            .rename(columns={"amount": "total_amount"})
            .sort_values(by="total_amount", ascending=False)
        )

        summary.to_csv(OUT_CSV_PATH, index=False)
        print(summary)

        conn = sqlite3.connect(DB_PATH)
        summary.to_sql("sales_summary", conn, if_exists="replace", index=False)

        check = pd.read_sql("SELECT * FROM sales_summary ORDER BY total_amount DESC", conn)
        print("\nData loaded into SQLite successfully:")
        print(check)
        logging.info("Sales ETL completed successfully.")
    except FileNotFoundError:
        logging.error("Input CSV not found: %s", CSV_PATH)
        raise SystemExit(1)
    except Exception as exc:
        logging.critical("Sales ETL failed: %s", exc)
        raise SystemExit(1)
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()