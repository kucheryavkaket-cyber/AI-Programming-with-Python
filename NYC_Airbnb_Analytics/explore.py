
# %%
import pandas as pd
from pathlib import Path


# Визначаємо шлях до папки проєкту.
BASE_DIR = Path(__file__).resolve().parent

# Визначаємо шлях до початкового CSV-файлу.
DATA_PATH = BASE_DIR / "data" / "AB_NYC_2019.csv"

# %%
# Завантажуємо початкові дані в DataFrame.
df = pd.read_csv(DATA_PATH)

# %%
# Переглядаємо перші п'ять рядків датасету.
df.head()

# %%
# Перевіряємо кількість рядків, колонок і типи даних.
df.info()

# %%
# Перевіряємо кількість пропущених значень у кожній колонці.
df.isna().sum()

# %%
# Перевіряємо кількість повністю однакових рядків.
print("Повні дублікати:", df.duplicated().sum())

# %%
# Перевіряємо, чи немає повторюваних ідентифікаторів оголошень.
print("Дублікати ID:", df["id"].duplicated().sum())

# %%
# Переглядаємо основні статистичні показники числових колонок.
df.describe()

# %%
# Перевіряємо унікальні значення текстових категорій.
print("Райони Нью-Йорка:")
print(df["neighbourhood_group"].value_counts())

print("\nТипи кімнат:")
print(df["room_type"].value_counts())

# %%
# Перевіряємо мінімальні та максимальні значення основних показників.
columns_to_check = [
    "price",
    "minimum_nights",
    "number_of_reviews",
    "reviews_per_month",
    "availability_365"
]

print("Мінімальні значення:")
print(df[columns_to_check].min())

print("\nМаксимальні значення:")
print(df[columns_to_check].max())

# %%
# Перевіряємо кількість оголошень із нульовою ціною.
print("Оголошення з нульовою ціною:", (df["price"] == 0).sum())

# Перевіряємо кількість оголошень із дуже високою ціною.
print("Оголошення з ціною від 5000:", (df["price"] >= 5000).sum())

# Перевіряємо кількість оголошень із тривалою мінімальною орендою.
print("Мінімальна оренда понад 365 ночей:", (df["minimum_nights"] > 365).sum())

# %%
# Підключаємося до бази SQLite.
import sqlite3

# Підключаємося до бази даних у папці проєкту.
db = sqlite3.connect(BASE_DIR / "nyc_airbnb_analytics.db")

# Підраховуємо кількість оголошень у кожному районі Нью-Йорка.
listings_by_borough = pd.read_sql("""
    SELECT
        neighbourhood_group,
        COUNT(*) AS listings_count,
        ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM listings), 1)
            AS listings_share_percent
    FROM listings
    GROUP BY neighbourhood_group
    ORDER BY listings_count DESC
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Виводимо результат запиту.
listings_by_borough

# %%
# Підключаємося до бази SQLite.
db = sqlite3.connect("nyc_airbnb_analytics.db")

# Розраховуємо середню ціну оренди в кожному районі.
average_price_by_borough = pd.read_sql("""
    SELECT
        neighbourhood_group,
        COUNT(*) AS listings_count,
        ROUND(AVG(price), 2) AS average_price
    FROM listings
    WHERE is_valid_price = 1
    GROUP BY neighbourhood_group
    ORDER BY average_price DESC
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Виводимо результат запиту.
average_price_by_borough

# %%
# Підключаємося до бази SQLite.
db = sqlite3.connect("nyc_airbnb_analytics.db")

# Знаходимо медіанну ціну оренди в кожному районі.
median_price_by_borough = pd.read_sql("""
    WITH ranked_prices AS (
        SELECT
            neighbourhood_group,
            price,
            ROW_NUMBER() OVER (
                PARTITION BY neighbourhood_group
                ORDER BY price
            ) AS row_num,
            COUNT(*) OVER (
                PARTITION BY neighbourhood_group
            ) AS total_count
        FROM listings
        WHERE is_valid_price = 1
    )
    SELECT
        neighbourhood_group,
        MAX(total_count) AS listings_count,
        ROUND(AVG(price), 2) AS median_price
    FROM ranked_prices
    WHERE row_num IN (
        (total_count + 1) / 2,
        (total_count + 2) / 2
    )
    GROUP BY neighbourhood_group
    ORDER BY median_price DESC
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Виводимо результат запиту.
median_price_by_borough

# %%
# Об'єднуємо результати розрахунку середньої та медіанної ціни.
price_comparison = average_price_by_borough[
    ["neighbourhood_group", "listings_count", "average_price"]
].merge(
    median_price_by_borough[
        ["neighbourhood_group", "median_price"]
    ],
    on="neighbourhood_group"
)

# Виводимо спільну таблицю для порівняння цін.
price_comparison

# %%
# Підключаємося до бази SQLite.
db = sqlite3.connect("nyc_airbnb_analytics.db")

# Порівнюємо ціни для різних типів житла.
price_by_room_type = pd.read_sql("""
    SELECT
        room_type,
        COUNT(*) AS listings_count,
        ROUND(AVG(price), 2) AS average_price
    FROM listings
    WHERE is_valid_price = 1
    GROUP BY room_type
    ORDER BY average_price DESC
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Виводимо результат запиту.
price_by_room_type


# %%
# Підключаємося до бази SQLite.
db = sqlite3.connect("nyc_airbnb_analytics.db")

# Знаходимо медіанну ціну для кожного типу житла.
median_price_by_room_type = pd.read_sql("""
    WITH ranked_prices AS (
        SELECT
            room_type,
            price,
            ROW_NUMBER() OVER (
                PARTITION BY room_type
                ORDER BY price
            ) AS row_num,
            COUNT(*) OVER (
                PARTITION BY room_type
            ) AS total_count
        FROM listings
        WHERE is_valid_price = 1
    )
    SELECT
        room_type,
        ROUND(AVG(price), 2) AS median_price
    FROM ranked_prices
    WHERE row_num IN (
        (total_count + 1) / 2,
        (total_count + 2) / 2
    )
    GROUP BY room_type
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Виводимо результат.
median_price_by_room_type

# %%
# Об'єднуємо результати розрахунку середньої та медіанної ціни.
price_comparison_by_room_type = price_by_room_type[
    ["room_type", "listings_count", "average_price"]
].merge(
    median_price_by_room_type,
    on="room_type"
)

# Виводимо спільну таблицю для порівняння цін.
price_comparison_by_room_type


# %%
# Визначаємо умовний поріг доступної ціни для кожного типу житла.
# Поріг становить 75% від медіанної ціни відповідного типу.

price_thresholds = median_price_by_room_type.copy()

price_thresholds["affordable_price_limit"] = (
    price_thresholds["median_price"] * 0.75
)

# Виводимо медіанну ціну та розрахований поріг.
price_thresholds

# %%
# Отримуємо оголошення з бази даних.
db = sqlite3.connect(BASE_DIR / "nyc_airbnb_analytics.db")

listings_with_thresholds = pd.read_sql("""
    SELECT
        id,
        neighbourhood_group,
        room_type,
        price
    FROM listings
    WHERE is_valid_price = 1
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Додаємо до кожного оголошення поріг для його типу житла.
listings_with_thresholds = listings_with_thresholds.merge(
    price_thresholds[["room_type", "affordable_price_limit"]],
    on="room_type"
)

# Перевіряємо результат об'єднання.
listings_with_thresholds.head()

# %%
# Позначаємо оголошення, ціна яких не перевищує встановлений поріг.
listings_with_thresholds["is_affordable"] = (
    listings_with_thresholds["price"]
    <= listings_with_thresholds["affordable_price_limit"]
)

# Підраховуємо доступні оголошення за районами та типами житла.
affordable_listings = (
    listings_with_thresholds[
        listings_with_thresholds["is_affordable"]
    ]
    .groupby(["neighbourhood_group", "room_type"])
    .size()
    .reset_index(name="affordable_listings_count")
    .sort_values(
        ["room_type", "affordable_listings_count"],
        ascending=[True, False]
    )
)

# Виводимо результати.
affordable_listings

# %%
# Підраховуємо загальну кількість оголошень
# для кожного типу житла в кожному районі.
total_listings_by_type = (
    listings_with_thresholds
    .groupby(["neighbourhood_group", "room_type"])
    .size()
    .reset_index(name="total_listings_count")
)

# Об'єднуємо загальну кількість із кількістю доступних оголошень.
affordable_comparison = affordable_listings.merge(
    total_listings_by_type,
    on=["neighbourhood_group", "room_type"]
)

# Розраховуємо частку доступних оголошень у відсотках.
affordable_comparison["affordable_share_percent"] = (
    affordable_comparison["affordable_listings_count"]
    / affordable_comparison["total_listings_count"]
    * 100
).round(1)

# Сортуємо результати за типом житла та часткою доступних оголошень.
affordable_comparison = affordable_comparison.sort_values(
    ["room_type", "affordable_share_percent"],
    ascending=[True, False]
)

# Виводимо результати.
affordable_comparison

# %%
# Завантажуємо ціну та кількість відгуків із бази даних.
# Використовуємо лише оголошення з дійсною ціною.

db = sqlite3.connect(BASE_DIR / "nyc_airbnb_analytics.db")

reviews_price = pd.read_sql("""
    SELECT
        price,
        number_of_reviews
    FROM listings
    WHERE is_valid_price = 1
""", db)

# Закриваємо підключення до бази даних.
db.close()

# Перевіряємо перші рядки та кількість записів.
print(reviews_price.head())
print("Кількість оголошень:", len(reviews_price))

# %%
# Розраховуємо коефіцієнт кореляції Спірмена
# між ціною оренди та кількістю відгуків.
spearman_correlation = reviews_price["price"].corr(
    reviews_price["number_of_reviews"],
    method="spearman"
)

print("Кореляція Спірмена:", round(spearman_correlation, 3))

# %%
import matplotlib.pyplot as plt

# Будуємо діаграму розсіювання для ціни та кількості відгуків.
plt.figure(figsize=(10, 6))

plt.scatter(
    reviews_price["number_of_reviews"],
    reviews_price["price"],
    alpha=0.3
)

plt.title("Price vs Number of Reviews")
plt.xlabel("Number of Reviews")
plt.ylabel("Price ($)")
plt.grid(True)

plt.show()
# %%
