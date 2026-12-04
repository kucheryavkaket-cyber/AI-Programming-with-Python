import pandas as pd
from .config import DATA_FILE

def load_data():
    try:
        df = pd.read_csv(DATA_FILE)
        return df
    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Файл із даними не знайдено: {DATA_FILE}"
        ) from error