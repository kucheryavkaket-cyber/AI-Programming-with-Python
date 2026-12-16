import pandas as pd
import sqlite3 as sql
from contextlib import closing
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "alzheimers_disease.csv"
DB_PATH = BASE_DIR / "alzheimers.db"



with closing(sql.connect(DB_PATH)) as conn:

    table_exists = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name='patients'
    """).fetchone()

    if table_exists is None:
        df = pd.read_csv(CSV_PATH)

        conn.execute("""
            CREATE TABLE patients (
                PatientID INTEGER PRIMARY KEY,
                Age INTEGER NOT NULL,
                BMI REAL NOT NULL,
                MMSE REAL NOT NULL,
                Diagnosis INTEGER NOT NULL,
                Gender INTEGER NOT NULL,
                Smoking INTEGER NOT NULL,
                PhysicalActivity INTEGER NOT NULL,
                SleepQuality INTEGER NOT NULL
            )
        """)

        df.to_sql(
            "patients",
            conn,
            if_exists="append",
            index=False
        )

        conn.commit()

        print("Database and patients table created successfully!")
        print(f"Number of records: {len(df)}")

    else:
        print("Table 'patients' already exists. No data was added.")