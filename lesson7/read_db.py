import pandas as pd
import sqlite3 as sql
from pathlib import Path
from contextlib import closing

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "my_app.db"

with closing(sql.connect(DB_PATH)) as conn:
    df = pd.read_sql_query(
        """
        SELECT PatientID, Age, Gender
        FROM patients
        WHERE Age > ?
        """,
        conn,
        params=(75,)
    )

    df2 = pd.read_sql_query(
        """
        SELECT PatientID, BMI, MMSE
        FROM health_metrics
        WHERE BMI > ?
        ORDER BY BMI DESC, PatientID ASC
        LIMIT 10;
        """,
        conn,
        params=(25,)
    )

print(df)
print(df2)