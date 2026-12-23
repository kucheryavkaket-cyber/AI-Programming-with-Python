import logging
import sqlite3
from pathlib import Path

import pandas as pd


# Визначаємо шлях до папки проєкту.
BASE_DIR = Path(__file__).resolve().parent

# Визначаємо шляхи до CSV, бази даних і лог-файлу.
DATA_PATH = BASE_DIR / "data" / "AB_NYC_2019.csv"
DB_PATH = BASE_DIR / "nyc_airbnb_analytics.db"
LOG_PATH = BASE_DIR / "app.log"


# Налаштовуємо запис інформації про роботу скрипту у файл app.log.
logging.basicConfig(
    filename=LOG_PATH,
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)

# Створюємо логер для скрипту підготовки даних.
log = logging.getLogger("prepare")

def check_file():
    """Перевіряє наявність початкового CSV-файлу."""

    if not DATA_PATH.exists():
        log.error("Не знайдено файл: %s", DATA_PATH)
        print("Не знайдено AB_NYC_2019.csv. Перевірте папку data.")
        return False

    log.info("Файл CSV знайдено: %s", DATA_PATH.name)
    return True

def load_data():
    """Завантажує початковий CSV-файл у DataFrame."""

    df = pd.read_csv(DATA_PATH)

    log.info("Завантажено рядків: %s", len(df))
    log.info("Кількість колонок: %s", len(df.columns))

    return df

def clean_column_names(df):
    """Очищує назви колонок від зайвих пробілів."""

    df.columns = df.columns.str.strip().str.replace(" ", "_")

    log.info("Назви колонок перевірено та нормалізовано.")

    return df

def convert_numeric_columns(df):
    """Перетворює показники, які повинні мати числовий тип."""

    numeric_columns = [
        "id",
        "host_id",
        "latitude",
        "longitude",
        "price",
        "minimum_nights",
        "number_of_reviews",
        "reviews_per_month",
        "calculated_host_listings_count",
        "availability_365"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    log.info("Перевірено та перетворено числові колонки: %s", len(numeric_columns))

    return df

def handle_missing_values(df):
    """Обробляє пропущені значення відповідно до змісту колонок."""

    # Замінюємо відсутні назви оголошень та імена господарів.
    name_missing = df["name"].isna().sum()
    host_missing = df["host_name"].isna().sum()

    df["name"] = df["name"].fillna("Unknown")
    df["host_name"] = df["host_name"].fillna("Unknown")

    log.info("Заповнено пропусків у name: %s", name_missing)
    log.info("Заповнено пропусків у host_name: %s", host_missing)

    # Інші пропуски не видаляємо автоматично.
    # Відсутність дати та кількості відгуків на місяць
    # може бути пов'язана з тим, що оголошення ще не має відгуків.
    log.info("Залишено пропуски в інших колонках без автоматичного видалення.")

    return df

def remove_duplicates(df):
    """Видаляє повні дублікати та повторювані ID оголошень."""

    # Видаляємо повністю однакові рядки.
    before = len(df)
    df = df.drop_duplicates()
    log.info("Видалено повних дублікатів: %s", before - len(df))

    # Кожне оголошення повинно мати унікальний ID.
    before = len(df)
    df = df.drop_duplicates(subset=["id"])
    log.info("Видалено дублікатів ID: %s", before - len(df))

    return df

def validate_prices(df):
    """Позначає оголошення з некоректною ціною."""

    # Ціна повинна бути більшою за нуль.
    df["is_valid_price"] = df["price"] > 0

    invalid_count = (~df["is_valid_price"]).sum()

    log.info("Оголошень із нульовою або некоректною ціною: %s", invalid_count)

    return df

def process_review_dates(df):
    """Перетворює дати та створює колонку з місяцем останнього відгуку."""

    # Перетворюємо текстові значення на формат дати.
    df["last_review"] = pd.to_datetime(df["last_review"], errors="coerce")

    # Витягуємо номер місяця з дати останнього відгуку.
    df["last_review_month"] = df["last_review"].dt.month

    log.info("Колонку last_review перетворено на тип дати.")
    log.info("Створено колонку last_review_month.")

    return df

def remove_impossible_values(df):
    """Видаляє записи з неможливими значеннями основних показників."""

    # Ці показники не можуть бути від'ємними.
    columns_to_check = [
        "minimum_nights",
        "number_of_reviews",
        "reviews_per_month",
        "calculated_host_listings_count",
        "availability_365"
    ]

    before = len(df)

    # Перевіряємо, що значення не від'ємне або відсутнє.
    # Пропущені значення залишаємо, а не видаляємо.
    valid_rows = (
        (df[columns_to_check] >= 0) |
        df[columns_to_check].isna()
    ).all(axis=1)

    df = df[valid_rows]

    log.info("Видалено рядків із від'ємними показниками: %s", before - len(df))

    return df

def save_to_database(df):
    """Створює таблицю listings і зберігає очищені дані в SQLite."""

    with sqlite3.connect(DB_PATH) as db:

        # Видаляємо попередню таблицю, якщо вона існує.
        db.execute("DROP TABLE IF EXISTS listings")

        # Створюємо таблицю з визначеними типами колонок.
        # id INTEGER PRIMARY KEY забезпечує унікальність оголошень.
        db.execute("""
            CREATE TABLE listings (
                id INTEGER PRIMARY KEY,
                name TEXT,
                host_id INTEGER,
                host_name TEXT,
                neighbourhood_group TEXT,
                neighbourhood TEXT,
                latitude REAL,
                longitude REAL,
                room_type TEXT,
                price INTEGER,
                minimum_nights INTEGER,
                number_of_reviews INTEGER,
                last_review TIMESTAMP,
                reviews_per_month REAL,
                calculated_host_listings_count INTEGER,
                availability_365 INTEGER,
                is_valid_price INTEGER,
                last_review_month REAL
            )
        """)

        # Записуємо очищені дані до створеної таблиці.
        df.to_sql("listings", db, if_exists="append", index=False)

    log.info("Записано до бази SQLite рядків: %s", len(df))

def main():
    """Виконує повний процес підготовки даних."""

    # Перевіряємо наявність початкового CSV-файлу.
    if not check_file():
        return

    # Завантажуємо дані та послідовно виконуємо очищення.
    df = load_data()
    df = clean_column_names(df)
    df = convert_numeric_columns(df)
    df = handle_missing_values(df)
    df = remove_duplicates(df)
    df = validate_prices(df)
    df = process_review_dates(df)
    df = remove_impossible_values(df)

    # Зберігаємо підготовлені дані в SQLite.
    save_to_database(df)

    log.info("Підготовку даних успішно завершено.")
    print("Підготовку даних успішно завершено.")


# Запускаємо головну функцію лише при безпосередньому запуску файлу.
if __name__ == "__main__":
    main()



