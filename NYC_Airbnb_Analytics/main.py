from pathlib import Path
import sqlite3
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

class ListingCreate(BaseModel):
    """Модель для перевірки даних нового оголошення."""

    name: str = Field(min_length=1)
    host_id: int = Field(gt=0)
    host_name: str = Field(min_length=1)
    neighbourhood_group: str
    neighbourhood: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    room_type: str
    price: int = Field(ge=0)
    minimum_nights: int = Field(gt=0)
    number_of_reviews: int = Field(ge=0)
    last_review: str | None = None
    reviews_per_month: float | None = None
    calculated_host_listings_count: int = Field(ge=0)
    availability_365: int = Field(ge=0, le=365)

    @field_validator(
        "name",
        "host_name",
        "neighbourhood_group",
        "neighbourhood",
        "room_type"
    )
    @classmethod
    def validate_text_fields(cls, value):
        """Перевіряє, що текстові поля не порожні та не містять лише пробіли."""
        value = value.strip()

        if not value or value == "0":
            raise ValueError("Field must contain valid text.")

        return value

class ListingUpdate(ListingCreate):
    """Модель для перевірки даних під час оновлення оголошення."""

class ListingPatch(BaseModel):
    """Модель для перевірки часткового оновлення оголошення."""

    name: str | None = None
    host_id: int | None = Field(default=None, gt=0)
    host_name: str | None = None
    neighbourhood_group: str | None = None
    neighbourhood: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    room_type: str | None = None
    price: int | None = Field(default=None, ge=0)
    minimum_nights: int | None = Field(default=None, gt=0)
    number_of_reviews: int | None = Field(default=None, ge=0)
    last_review: str | None = None
    reviews_per_month: float | None = None
    calculated_host_listings_count: int | None = Field(default=None, ge=0)
    availability_365: int | None = Field(default=None, ge=0, le=365)

# Визначаємо шлях до папки проєкту
BASE_DIR = Path(__file__).resolve().parent

# Шлях до SQLite-бази даних
DB_PATH = BASE_DIR / "nyc_airbnb_analytics.db"

# Налаштування журналу подій API
LOG_PATH = BASE_DIR / "app.log"

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

# Створюємо FastAPI-застосунок
app = FastAPI(
    title="NYC Airbnb Analytics API",
    description="API для роботи з даними оголошень Airbnb у Нью-Йорку",
    version="1.0.0"
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    """Обробляє та записує помилки валідації запитів."""

    logging.warning(
        "Validation error on %s %s: %s",
        request.method,
        request.url.path,
        exc.errors()
    )

    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "field": ".".join(str(part) for part in error["loc"]),
                    "message": error["msg"]
                }
                for error in exc.errors()
            ]
        }
    )

@app.get("/api/info")
def get_api_info():
    """Повертає інформацію про API та підключення до бази даних."""

    # Перевіряємо, чи існує файл бази даних
    if not DB_PATH.exists():
        logging.error("Database file not found")
        return {
            "status": "error",
            "message": "Database file not found"
        }

    logging.info("API information requested")

    return {
        "name": "NYC Airbnb Analytics API",
        "status": "running",
        "database": "connected"
    }

@app.get("/api/analytics/overview")
def get_overview():
    """Повертає основні показники ринку Airbnb."""

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_listings,
                ROUND(AVG(price), 2) AS average_price,
                COUNT(DISTINCT neighbourhood_group) AS boroughs_count
            FROM listings
            WHERE is_valid_price = 1
        """)

        result = cursor.fetchone()
        conn.close()

        overview = {
            "total_listings": result[0],
            "average_price": result[1],
            "boroughs_count": result[2]
        }

        logging.info("Retrieved market overview statistics")

        return overview

    except sqlite3.Error:
        logging.exception("Error retrieving market overview")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve market overview"
        )

@app.get("/api/analytics/boroughs")
def get_borough_statistics():
    """Повертає кількість оголошень у кожному районі Нью-Йорка."""

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                neighbourhood_group,
                COUNT(*) AS listings_count
            FROM listings
            WHERE is_valid_price = 1
            GROUP BY neighbourhood_group
            ORDER BY listings_count DESC
        """)

        results = cursor.fetchall()
        conn.close()

        boroughs = [
            {
                "borough": row[0],
                "listings_count": row[1]
            }
            for row in results
        ]

        logging.info("Retrieved listing counts by borough")

        return {"boroughs": boroughs}

    except sqlite3.Error:
        logging.exception("Error retrieving borough statistics")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve borough statistics"
        )

@app.get("/api/analytics/prices")
def get_price_statistics():
    """Повертає середню та медіанну ціну за районами і категоріями житла."""

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                neighbourhood_group,
                room_type,
                ROUND(AVG(price), 2) AS average_price,
                COUNT(*) AS listings_count
            FROM listings
            WHERE is_valid_price = 1
            GROUP BY neighbourhood_group, room_type
            ORDER BY neighbourhood_group, average_price DESC
        """)

        results = cursor.fetchall()
        conn.close()

        price_statistics = [
            {
                "borough": row[0],
                "room_type": row[1],
                "average_price": row[2],
                "listings_count": row[3]
            }
            for row in results
        ]

        logging.info("Retrieved average prices by borough and room type")

        return {"price_statistics": price_statistics}

    except sqlite3.Error:
        logging.exception("Error retrieving price statistics")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve price statistics"
        )

@app.get("/api/listings")
def get_listings(limit: int = 100, offset: int = 0):
    """Повертає оголошення з бази даних частинами."""

    # Перевіряємо коректність параметрів пагінації
    if limit < 1 or limit > 500:
        return {"error": "Limit must be between 1 and 500"}

    if offset < 0:
        return {"error": "Offset cannot be negative"}

    try:
        # Відкриваємо підключення до SQLite
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        # Отримуємо загальну кількість оголошень
        cursor.execute("SELECT COUNT(*) FROM listings")
        total = cursor.fetchone()[0]

        # Отримуємо лише потрібну частину записів
        cursor.execute(
            "SELECT * FROM listings LIMIT ? OFFSET ?",
            (limit, offset)
        )

        listings = [dict(row) for row in cursor.fetchall()]

        conn.close()

        logging.info(
            "Retrieved %s listings (offset: %s)",
            len(listings),
            offset
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "listings": listings
        }

    except sqlite3.Error:
        logging.exception("Error retrieving listings")
        return {"error": "Could not retrieve listings"}

@app.get("/api/listings/{listing_id}")
def get_listing(listing_id: int):
    """Повертає одне оголошення за його ID."""

    try:
        # Відкриваємо підключення до бази даних
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        # Шукаємо оголошення за унікальним ID
        cursor.execute(
            "SELECT * FROM listings WHERE id = ?",
            (listing_id,)
        )

        listing = cursor.fetchone()

        conn.close()

        # Якщо оголошення не знайдено
        if listing is None:
            logging.warning("Listing with ID %s not found", listing_id)
            raise HTTPException(
                status_code=404,
                detail="Listing not found"
            )

        logging.info("Retrieved listing with ID %s", listing_id)

        return dict(listing)

    except sqlite3.Error:
        logging.exception("Error retrieving listing with ID %s", listing_id)
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )

@app.post("/api/listings", status_code=201)
def create_listing(listing: ListingCreate):
    """Створює нове оголошення в базі даних."""

    data = listing.model_dump()

    # Визначаємо, чи ціна є допустимою для аналітики
    is_valid_price = int(data["price"] > 0)

    # Визначаємо місяць останнього відгуку
    last_review_month = (
        int(data["last_review"][5:7])
        if data["last_review"]
        else None
    )

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO listings (
                name, host_id, host_name,
                neighbourhood_group, neighbourhood,
                latitude, longitude, room_type,
                price, minimum_nights, number_of_reviews,
                last_review, reviews_per_month,
                calculated_host_listings_count,
                availability_365, is_valid_price,
                last_review_month
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["name"],
                data["host_id"],
                data["host_name"],
                data["neighbourhood_group"],
                data["neighbourhood"],
                data["latitude"],
                data["longitude"],
                data["room_type"],
                data["price"],
                data["minimum_nights"],
                data["number_of_reviews"],
                data["last_review"],
                data["reviews_per_month"],
                data["calculated_host_listings_count"],
                data["availability_365"],
                is_valid_price,
                last_review_month
            )
        )

        # Отримуємо ID щойно створеного оголошення
        listing_id = cursor.lastrowid

        conn.commit()

        # Отримуємо створений запис із бази
        cursor.execute(
            "SELECT * FROM listings WHERE id = ?",
            (listing_id,)
        )
        new_listing = dict(cursor.fetchone())

        conn.close()

        logging.info("Created listing with ID %s", listing_id)

        return new_listing

    except sqlite3.Error:
        logging.exception("Error creating listing")
        raise HTTPException(
            status_code=500,
            detail="Could not create listing"
        )

@app.put("/api/listings/{listing_id}")
def update_listing(listing_id: int, listing: ListingUpdate):
    """Оновлює дані оголошення за його ID."""

    data = listing.model_dump()

    # Перераховуємо похідні поля
    is_valid_price = int(data["price"] > 0)

    last_review_month = (
        int(data["last_review"][5:7])
        if data["last_review"]
        else None
    )

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Перевіряємо, чи існує оголошення
        cursor.execute(
            "SELECT id FROM listings WHERE id = ?",
            (listing_id,)
        )

        if cursor.fetchone() is None:
            conn.close()
            logging.warning(
                "Cannot update listing: ID %s not found",
                listing_id
            )
            raise HTTPException(
                status_code=404,
                detail="Listing not found"
            )

        # Оновлюємо всі поля оголошення
        cursor.execute(
            """
            UPDATE listings
            SET name = ?, host_id = ?, host_name = ?,
                neighbourhood_group = ?, neighbourhood = ?,
                latitude = ?, longitude = ?, room_type = ?,
                price = ?, minimum_nights = ?, number_of_reviews = ?,
                last_review = ?, reviews_per_month = ?,
                calculated_host_listings_count = ?,
                availability_365 = ?, is_valid_price = ?,
                last_review_month = ?
            WHERE id = ?
            """,
            (
                data["name"],
                data["host_id"],
                data["host_name"],
                data["neighbourhood_group"],
                data["neighbourhood"],
                data["latitude"],
                data["longitude"],
                data["room_type"],
                data["price"],
                data["minimum_nights"],
                data["number_of_reviews"],
                data["last_review"],
                data["reviews_per_month"],
                data["calculated_host_listings_count"],
                data["availability_365"],
                is_valid_price,
                last_review_month,
                listing_id
            )
        )

        conn.commit()

        # Отримуємо оновлений запис
        cursor.execute(
            "SELECT * FROM listings WHERE id = ?",
            (listing_id,)
        )
        updated_listing = dict(cursor.fetchone())

        conn.close()

        logging.info("Updated listing with ID %s", listing_id)

        return updated_listing

    except sqlite3.Error:
        logging.exception(
            "Error updating listing with ID %s",
            listing_id
        )
        raise HTTPException(
            status_code=500,
            detail="Could not update listing"
        )

@app.patch("/api/listings/{listing_id}")
def patch_listing(listing_id: int, listing: ListingPatch):
    """Частково оновлює дані оголошення за його ID."""

    # Отримуємо лише ті поля, які користувач передав для оновлення.
    data = listing.model_dump(exclude_unset=True)

    if not data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM listings WHERE id = ?",
            (listing_id,)
        )
        current_listing = cursor.fetchone()

        if current_listing is None:
            conn.close()
            logging.warning(
                "Cannot patch listing: ID %s not found", listing_id
            )
            raise HTTPException(
                status_code=404,
                detail="Listing not found"
            )

        # Об'єднуємо поточні дані з новими значеннями.
        updated_data = dict(current_listing)
        updated_data.update(data)

        # Перераховуємо похідні поля після оновлення.
        updated_data["is_valid_price"] = int(updated_data["price"] > 0)

        last_review = updated_data["last_review"]
        updated_data["last_review_month"] = (
            int(last_review[5:7]) if last_review else None
        )

        # Формуємо SQL-запит для оновлення лише переданих полів.
        fields = list(data.keys())
        set_clause = ", ".join(f"{field} = ?" for field in fields)

        values = [updated_data[field] for field in fields]

        # Оновлюємо також автоматично обчислювані поля.
        set_clause += ", is_valid_price = ?, last_review_month = ?"
        values.extend([
            updated_data["is_valid_price"],
            updated_data["last_review_month"],
            listing_id
        ])

        cursor.execute(
            f"UPDATE listings SET {set_clause} WHERE id = ?",
            values
        )

        conn.commit()

        cursor.execute(
            "SELECT * FROM listings WHERE id = ?",
            (listing_id,)
        )
        patched_listing = dict(cursor.fetchone())

        conn.close()

        logging.info("Patched listing with ID %s", listing_id)

        return patched_listing

    except sqlite3.Error:
        logging.exception(
            "Error patching listing with ID %s", listing_id
        )
        raise HTTPException(
            status_code=500,
            detail="Could not patch listing"
        )

@app.delete("/api/listings/{listing_id}", status_code=204)
def delete_listing(listing_id: int):
    """Видаляє оголошення з бази даних за його ID."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id FROM listings WHERE id = ?",
            (listing_id,)
        )

        if cursor.fetchone() is None:
            conn.close()
            logging.warning(
                "Cannot delete listing: ID %s not found", listing_id
            )
            raise HTTPException(
                status_code=404,
                detail="Listing not found"
            )

        cursor.execute(
            "DELETE FROM listings WHERE id = ?",
            (listing_id,)
        )

        conn.commit()
        conn.close()

        logging.info("Deleted listing with ID %s", listing_id)

    except sqlite3.Error:
        logging.exception(
            "Error deleting listing with ID %s", listing_id
        )
        raise HTTPException(
            status_code=500,
            detail="Could not delete listing"
        )

