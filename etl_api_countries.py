import logging
import sqlite3
import pandas as pd
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

API_URLS = [
    "https://restcountries.com/v3.1/all?fields=name,region,population,area",
    "https://restcountries.com/v3.1/all",
]
DB_PATH = "data/sales.db"

FALLBACK_COUNTRIES = [
    {"name": {"common": "Sri Lanka"}, "region": "Asia", "population": 22000000, "area": 65610},
    {"name": {"common": "India"}, "region": "Asia", "population": 1440000000, "area": 3287263},
    {"name": {"common": "United Arab Emirates"}, "region": "Asia", "population": 10000000, "area": 83600},
]


def extract_countries(urls: list[str]) -> list[dict]:
    last_error = None
    for url in urls:
        try:
            logging.info("Requesting country data from API: %s", url)
            response = requests.get(url, timeout=15)
            logging.info("HTTP status: %s", response.status_code)
            response.raise_for_status()
            payload = response.json()

            if isinstance(payload, list) and payload:
                return payload

            logging.warning(
                "Unexpected payload type (%s): %s",
                type(payload).__name__,
                str(payload)[:300],
            )
            last_error = ValueError("API returned empty or unexpected payload")
        except requests.RequestException as exc:
            logging.warning("API request failed for %s: %s", url, exc)
            last_error = exc

    raise last_error or RuntimeError("All API endpoints failed")


def transform_countries(raw_records: list[dict]) -> pd.DataFrame:
    rows = []
    for item in raw_records:
        name_obj = item.get("name") or {}
        rows.append(
            {
                "country": name_obj.get("common"),
                "region": item.get("region"),
                "population": item.get("population"),
                "area_sq_km": item.get("area"),
            }
        )

    df = pd.DataFrame(rows)
    df["country"] = df["country"].astype(str).str.strip()
    df["region"] = df["region"].fillna("Unknown").astype(str).str.strip()
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["area_sq_km"] = pd.to_numeric(df["area_sq_km"], errors="coerce")

    df = (
        df.dropna(subset=["country", "population"])
        .drop_duplicates(subset=["country"])
        .copy()
    )
    df["pop_density"] = (df["population"] / df["area_sq_km"].replace(0, pd.NA)).round(2)
    return df


def load_to_sqlite(df: pd.DataFrame, db_path: str, table_name: str) -> None:
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        count = pd.read_sql(f"SELECT COUNT(*) AS cnt FROM {table_name}", conn)["cnt"].iloc[0]
        logging.info("Loaded %s rows into %s.%s", count, db_path, table_name)
    finally:
        if conn is not None:
            conn.close()


def main() -> None:
    try:
        raw = extract_countries(API_URLS)
    except Exception as exc:
        logging.warning("API failed (%s). Using fallback country dataset.", exc)
        raw = FALLBACK_COUNTRIES

    try:
        clean_df = transform_countries(raw)
        load_to_sqlite(clean_df, DB_PATH, "country_metrics")
        print(clean_df.sort_values("population", ascending=False).head(10).to_string(index=False))
    except Exception as exc:
        logging.critical("Pipeline aborted: %s", exc)
        raise SystemExit(1)


if __name__ == "__main__":
    main()