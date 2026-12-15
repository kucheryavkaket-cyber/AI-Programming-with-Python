import pandas as pd
import sqlite3 as sql
from contextlib import closing
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "alzheimers_disease.csv"
DB_PATH = BASE_DIR / "alzheimers.db"

df = pd.read_csv(CSV_PATH)
print(df.head())

with closing(sql.connect(DB_PATH)) as conn:
    df.to_sql(
        "patients",
        conn,
        if_exists="fail",
        index=False
    )

print("Database and patients table created successfully!")
print(f"Number of records: {len(df)}")