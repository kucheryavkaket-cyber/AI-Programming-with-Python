import streamlit as st
import requests
import pandas as pd
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageDraw
import joblib

# Адреса нашого FastAPI
API_URL = "http://127.0.0.1:8000"

# Шляхи до збереженої ML-моделі та препроцесора
MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_PATH = MODEL_DIR / "ridge_model.joblib"
PREPROCESSOR_PATH = MODEL_DIR / "preprocessor.joblib"

# Завантажуємо ML-модель і препроцесор
@st.cache_resource
def load_ml_artifacts():
    model = joblib.load(MODEL_PATH)
    preprocessor = joblib.load(PREPROCESSOR_PATH)

    return model, preprocessor

# Завантажуємо доступні категорії та координати для прогнозування
@st.cache_data
def load_prediction_options():
    data_path = Path(__file__).resolve().parent / "data" / "AB_NYC_2019.csv"

    options = pd.read_csv(
        data_path,
        usecols=[
            "neighbourhood_group",
            "neighbourhood",
            "room_type",
            "latitude",
            "longitude"
        ]
    )

    return options

# Налаштування сторінки Streamlit
st.set_page_config(
    page_title="NYC Airbnb Analytics",
    page_icon="🏙️",
    layout="wide"
)

st.title("NYC Airbnb Market Analytics")

# Бічне меню для переходу між сторінками
st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a page:",
    [
        "Market Overview",
        "Analytics",
        "Listings",
        "Map",
        "Data Management",
        "Price Prediction",
        "About"
    ]
)

# Відображаємо заголовок вибраної сторінки
st.title(page)

# Перевіряємо з'єднання з FastAPI
try:
    response = requests.get(f"{API_URL}/api/info", timeout=5)
    response.raise_for_status()
    api_connected = True

except requests.exceptions.RequestException:
    api_connected = False

if not api_connected:
    st.error("Unable to connect to the server. Please try again later.")


if page == "Market Overview" and api_connected:

    try:
        # Отримуємо загальну статистику ринку
        overview_response = requests.get(
            f"{API_URL}/api/analytics/overview",
            timeout=10
        )
        overview_response.raise_for_status()
        overview = overview_response.json()

        # Отримуємо статистику за районами
        boroughs_response = requests.get(
            f"{API_URL}/api/analytics/boroughs",
            timeout=10
        )
        boroughs_response.raise_for_status()
        boroughs_data = boroughs_response.json()
        boroughs = pd.DataFrame(boroughs_data["boroughs"])
   

        # Отримуємо статистику цін
        prices_response = requests.get(
            f"{API_URL}/api/analytics/prices",
            timeout=10
        )
        prices_response.raise_for_status()
        prices_data = prices_response.json()
        prices = pd.DataFrame(prices_data["price_statistics"])

        # Отримуємо кількість різних типів житла
        listings_response = requests.get(
            f"{API_URL}/api/listings",
            params={"limit": 500, "offset": 0},
            timeout=10
        )
        listings_response.raise_for_status()
        listings_data = listings_response.json()

        room_types_count = len(
            set(
                listing["room_type"]
                for listing in listings_data["listings"]
            )
        )

        st.subheader("NYC Airbnb Market at a Glance")

        # Основні показники ринку
        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Valid Listings",
            f"{overview['total_listings']:,}"
        )

        col2.metric(
            "Average Price",
            f"${overview['average_price']:,.2f}"
        )

        col3.metric(
            "Boroughs",
            overview["boroughs_count"]
        )

        col4.metric(
            "Room Types",
            room_types_count
        )

        st.divider()

        # Розподіл оголошень за районами
        st.subheader("Listings Distribution by Borough")

        if not boroughs.empty:
            st.bar_chart(
                boroughs,
                x="borough",
                y="listings_count",
                x_label="Borough",
                y_label="Number of Listings"
            )

        st.divider()

        # Середня ціна за районами та типами житла
        st.subheader("Average Price by Borough and Room Type")

        if not prices.empty:
            price_pivot = prices.pivot(
                index="borough",
                columns="room_type",
                values="average_price"
            )

            st.bar_chart(
                price_pivot,
                x_label="Borough",
                y_label="Average Price (USD)"
            )

        # Основні висновки на основі отриманих даних
        st.subheader("Key Market Insights")

        # Район із найбільшою кількістю оголошень
        top_borough = boroughs.loc[
            boroughs["listings_count"].idxmax()
        ]

        # Розраховуємо зважену середню ціну для кожного району.
        # Кількість оголошень кожного типу житла враховується
        # як вага під час розрахунку.

        prices["weighted_price"] = (
            prices["average_price"] * prices["listings_count"]
        )

        borough_avg_prices = (
            prices.groupby("borough")
            .apply(
                lambda group: (
                    group["weighted_price"].sum()
                    / group["listings_count"].sum()
                ),
                include_groups=False
            )
        )

        # Визначаємо район із найвищою зваженою середньою ціною.
        most_expensive_borough = borough_avg_prices.idxmax()
        highest_average_price = borough_avg_prices.max()

        # Найпопулярніший тип житла за кількістю оголошень
        room_type_counts = (
            prices.groupby("room_type")["listings_count"].sum()
        )

        most_common_room_type = room_type_counts.idxmax()

        # Відображення аналітичних висновків
        col1, col2 = st.columns(2)

        with col1:
            st.info(
                f"**Largest Airbnb market:** "
                f"{top_borough['borough']} "
                f"with {top_borough['listings_count']:,} listings."
            )

            st.info(
                f"**Most expensive borough:** "
                f"{most_expensive_borough} "
                f"with an average price of "
                f"${highest_average_price:,.2f}."
            )

        with col2:
            st.info(
                f"**Most common room type:** "
                f"{most_common_room_type}."
            )

            st.info(
                f"**Total valid listings:** "
                f"{overview['total_listings']:,} "
                f"across {overview['boroughs_count']} boroughs."
            )

    except requests.exceptions.RequestException as error:
        st.error(f"Could not load market statistics: {error}")

    except (KeyError, ValueError, TypeError) as error:
        st.error(f"Could not process market data: {error}")


if page == "Analytics" and api_connected:
    st.subheader("NYC Airbnb Market Analytics")

    # Отримуємо статистику за районами
    try:
        boroughs_response = requests.get(
            f"{API_URL}/api/analytics/boroughs",
            timeout=10
        )
        boroughs_response.raise_for_status()

        boroughs_data = boroughs_response.json()
        boroughs_df = pd.DataFrame(boroughs_data["boroughs"])

        st.subheader("Listings Distribution by Borough")

        col1, col2 = st.columns(2)

        with col1:
            st.dataframe(
                boroughs_df,
                use_container_width=True,
                hide_index=True
            )

        with col2:
            chart_data = boroughs_df.set_index("borough")
            st.bar_chart(chart_data["listings_count"])

        # Визначаємо район із найбільшою кількістю оголошень
        if not boroughs_df.empty:
            top_borough = boroughs_df.loc[
                boroughs_df["listings_count"].idxmax()
            ]

            st.info(
                f"**Key finding:** {top_borough['borough']} "
                f"has the highest number of Airbnb listings "
                f"({top_borough['listings_count']:,})."
            )
        else:
            st.warning("No borough statistics available.")

    except requests.exceptions.RequestException as error:
        st.error(f"Could not load borough statistics: {error}")

    # Отримуємо середні ціни за районами та категоріями житла
    try:
        prices_response = requests.get(
            f"{API_URL}/api/analytics/prices",
            timeout=10
        )
        prices_response.raise_for_status()

        prices_data = prices_response.json()
        prices_df = pd.DataFrame(prices_data["price_statistics"])

        # Фільтри для вибору району та категорії житла
        borough_options = ["All Boroughs"] + sorted(
            prices_df["borough"].unique().tolist()
        )

        selected_borough = st.selectbox(
            "Filter by Borough:",
            borough_options,
            key="analytics_borough"
        )

        room_type_options = ["All Room Types"] + sorted(
            prices_df["room_type"].unique().tolist()
        )

        selected_room_type = st.selectbox(
            "Filter by Room Type:",
            room_type_options,
            key="analytics_room_type"
        )

        filtered_prices_df = prices_df.copy()

        if selected_borough != "All Boroughs":
            filtered_prices_df = filtered_prices_df[
                filtered_prices_df["borough"] == selected_borough
            ]

        if selected_room_type != "All Room Types":
            filtered_prices_df = filtered_prices_df[
                filtered_prices_df["room_type"] == selected_room_type
            ]

        st.subheader("Average Price by Borough and Room Type")

        if not filtered_prices_df.empty:
            st.dataframe(
                filtered_prices_df,
                use_container_width=True,
                hide_index=True
            )

            # Перетворюємо таблицю для побудови порівняльної діаграми
            price_chart = filtered_prices_df.pivot(
                index="borough",
                columns="room_type",
                values="average_price"
            )

            st.bar_chart(price_chart)

            # Визначаємо район і тип житла з найвищою середньою ціною
            highest_price = filtered_prices_df.loc[
                filtered_prices_df["average_price"].idxmax()
            ]

            st.info(
                f"**Key finding:** {highest_price['room_type']} "
                f"in {highest_price['borough']} has the highest "
                f"average price (${highest_price['average_price']:,.2f})."
            )
        else:
            st.warning("No price data available for the selected filters.")

    except requests.exceptions.RequestException as error:
        st.error(f"Could not load price statistics: {error}")

# Сторінка перегляду оголошень
if page == "Listings" and api_connected:
    st.subheader("Airbnb Listings")

    # Кількість оголошень на одній сторінці
    page_size = 100

    # Номер поточної сторінки
    if "current_page" not in st.session_state:
        st.session_state.current_page = 1

    try:
        # Розраховуємо, з якого запису починати завантаження
        offset = (st.session_state.current_page - 1) * page_size

        listings_response = requests.get(
            f"{API_URL}/api/listings",
            params={"limit": page_size, "offset": offset},
            timeout=10
        )

        listings_response.raise_for_status()

        data = listings_response.json()
        listings = data["listings"]

        st.write(f"Total listings: {data['total']:,}")

        # Перетворюємо список оголошень на таблицю pandas
        listings_df = pd.DataFrame(listings)

        if listings_df.empty:
            st.info("No listings available.")
        else:
            # Створюємо список районів для фільтра
            boroughs = ["All Boroughs"] + sorted(
                listings_df["neighbourhood_group"].dropna().unique().tolist()
            )

            selected_borough = st.selectbox(
                "Filter by Borough:",
                boroughs,
                key="listings_borough"
            )

            # Фільтруємо оголошення за вибраним районом
            if selected_borough != "All Boroughs":
                listings_df = listings_df[
                    listings_df["neighbourhood_group"] == selected_borough
                ]

            # Створюємо список типів житла для фільтра
            room_types = ["All Room Types"] + sorted(
                pd.DataFrame(listings)["room_type"].dropna().unique().tolist()
            )

            selected_room_type = st.selectbox(
                "Filter by Room Type:",
                room_types,
                key="listings_room_type"
            )

            # Фільтруємо оголошення за вибраним типом житла
            if selected_room_type != "All Room Types":
                listings_df = listings_df[
                    listings_df["room_type"] == selected_room_type
                ]

            # Перевіряємо результат після застосування фільтрів
            if listings_df.empty:
                st.info("No listings match the selected filters.")
            else:
                st.dataframe(listings_df, use_container_width=True)

            # Визначаємо загальну кількість сторінок
            total_pages = (data["total"] + page_size - 1) // page_size

            # Кнопки навігації між сторінками
            col1, col2, col3 = st.columns([1, 2, 1])

            with col1:
                if st.button("Previous", disabled=st.session_state.current_page == 1):
                    st.session_state.current_page -= 1
                    st.rerun()

            with col2:
                st.write(
                    f"Page {st.session_state.current_page} of {total_pages}"
                )

            with col3:
                if st.button(
                    "Next",
                    disabled=st.session_state.current_page >= total_pages
                ):
                    st.session_state.current_page += 1
                    st.rerun()

    except requests.exceptions.RequestException as error:
        st.error(f"Could not load listings: {error}")

# --------------------------------------------------
# MAP
# --------------------------------------------------
if page == "Map" and api_connected:
    st.subheader("NYC Airbnb Listings Map")

    # Визначаємо шлях до PNG-карти
    BASE_DIR = Path(__file__).resolve().parent
    MAP_PATH = BASE_DIR / "data" / "nyc_map.png"

    if not MAP_PATH.exists():
        st.error("Map image not found. Please check the file location.")

    else:
        # Відкриваємо карту
        map_image = Image.open(MAP_PATH).convert("RGB")

        # Географічні межі Нью-Йорка (початкове наближення)
        min_lon = -74.2591
        max_lon = -73.7004
        min_lat = 40.4774
        max_lat = 40.9176

        # Вибір режиму роботи з картою
        map_mode = st.radio(
            "Choose map mode:",
            ["Search by ID", "Show All Listings"],
            horizontal=True
        )

        # --------------------------------------------------
        # SEARCH BY ID
        # --------------------------------------------------
        if map_mode == "Search by ID":
            st.subheader("Find a Listing by ID")

            with st.form("search_listing_form"):
                search_listing_id = st.number_input(
                    "Enter Listing ID",
                    min_value=1,
                    step=1
                )

                search_submitted = st.form_submit_button("Search")

            if search_submitted:
                try:
                    response = requests.get(
                        f"{API_URL}/api/listings/{int(search_listing_id)}",
                        timeout=10
                    )

                    response.raise_for_status()
                    listing = response.json()

                    st.success("Listing found!")

                    # Відображаємо інформацію про оголошення
                    st.write(f"**Listing ID:** {listing['id']}")
                    st.write(f"**Name:** {listing['name']}")
                    st.write(f"**Borough:** {listing['neighbourhood_group']}")
                    st.write(f"**Neighbourhood:** {listing['neighbourhood']}")
                    st.write(f"**Room Type:** {listing['room_type']}")
                    st.write(f"**Price:** ${listing['price']}")

                    latitude = listing["latitude"]
                    longitude = listing["longitude"]

                    st.write("**Coordinates:**")
                    st.write(f"Latitude: {latitude}")
                    st.write(f"Longitude: {longitude}")

                    # Перевіряємо географічні межі
                    if (
                        min_lat <= latitude <= max_lat
                        and min_lon <= longitude <= max_lon
                    ):
                        # Перетворюємо координати на пікселі
                        x = int(
                            (longitude - min_lon)
                            / (max_lon - min_lon)
                            * map_image.width
                        )

                        y = int(
                            (max_lat - latitude)
                            / (max_lat - min_lat)
                            * map_image.height
                        )

                        # Малюємо маркер
                        draw = ImageDraw.Draw(map_image)

                        marker_radius = 12

                        draw.ellipse(
                            (
                                x - marker_radius,
                                y - marker_radius,
                                x + marker_radius,
                                y + marker_radius
                            ),
                            fill="red",
                            outline="white",
                            width=3
                        )

                        st.subheader("Listing Location on Map")

                        image_buffer = BytesIO()
                        map_image.save(image_buffer, format="PNG")

                        st.image(
                            image_buffer.getvalue(),
                            caption=f"Listing {listing['id']} location",
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Listing coordinates are outside the map boundaries."
                        )

                except requests.exceptions.HTTPError:
                    if response.status_code == 404:
                        st.warning("Listing not found. Please check the ID.")
                    else:
                        st.error(f"API error: {response.text}")

                except requests.exceptions.RequestException as error:
                    st.error(f"Connection error: {error}")

                # --------------------------------------------------
        # SHOW ALL LISTINGS WITH FILTERS
        # --------------------------------------------------
        elif map_mode == "Show All Listings":
            st.subheader("Explore Airbnb Listings")

            # Фільтр за районом Нью-Йорка
            borough_options = [
                "All Boroughs",
                "Manhattan",
                "Brooklyn",
                "Queens",
                "Bronx",
                "Staten Island"
            ]

            selected_borough = st.selectbox(
                "Filter by Borough:",
                boroughs,
                key="map_borough"
            )

            # Фільтр за типом житла
            room_type_options = [
                "All Room Types",
                "Entire home/apt",
                "Private room",
                "Shared room"
            ]

            selected_room_type = st.selectbox(
                "Filter by Room Type:",
                room_type_options
            )

            if st.button("Load Listings on Map"):
                try:
                    all_listings = []
                    offset = 0
                    limit = 500
                    total_listings = None

                    # Завантажуємо оголошення частинами
                    with st.spinner("Loading listings..."):
                        while True:
                            response = requests.get(
                                f"{API_URL}/api/listings",
                                params={
                                    "limit": limit,
                                    "offset": offset
                                },
                                timeout=30
                            )

                            response.raise_for_status()
                            data = response.json()

                            if total_listings is None:
                                total_listings = data["total"]

                            current_listings = data["listings"]

                            all_listings.extend(current_listings)

                            if not current_listings:
                                break

                            offset += len(current_listings)

                            if offset >= total_listings:
                                break

                    # Застосовуємо фільтри
                    filtered_listings = all_listings

                    if selected_borough != "All Boroughs":
                        filtered_listings = [
                            listing
                            for listing in filtered_listings
                            if listing["neighbourhood_group"]
                            == selected_borough
                        ]

                    if selected_room_type != "All Room Types":
                        filtered_listings = [
                            listing
                            for listing in filtered_listings
                            if listing["room_type"]
                            == selected_room_type
                        ]

                    # Кольори для різних типів житла
                    room_colors = {
                        "Entire home/apt": "red",
                        "Private room": "blue",
                        "Shared room": "green"
                    }

                    draw = ImageDraw.Draw(map_image)

                    displayed_count = 0

                    # Відображаємо тільки оголошення, що відповідають фільтрам
                    for listing in filtered_listings:
                        latitude = listing["latitude"]
                        longitude = listing["longitude"]

                        if (
                            latitude is not None
                            and longitude is not None
                            and min_lat <= latitude <= max_lat
                            and min_lon <= longitude <= max_lon
                        ):
                            x = int(
                                (longitude - min_lon)
                                / (max_lon - min_lon)
                                * map_image.width
                            )

                            y = int(
                                (max_lat - latitude)
                                / (max_lat - min_lat)
                                * map_image.height
                            )

                            color = room_colors.get(
                                listing["room_type"],
                                "black"
                            )

                            draw.ellipse(
                                (x - 3, y - 3, x + 3, y + 3),
                                fill=color
                            )

                            displayed_count += 1

                    # Показуємо результат
                    st.success(
                        f"Displayed {displayed_count} listings on the map."
                    )

                    st.write(
                        f"**Selected Borough:** {selected_borough}"
                    )

                    st.write(
                        f"**Selected Room Type:** {selected_room_type}"
                    )

                    # Легенда карти
                    st.markdown("**Map Legend:**")
                    st.markdown(
                        "- 🔴 Red — Entire home/apt\n"
                        "- 🔵 Blue — Private room\n"
                        "- 🟢 Green — Shared room"
                    )

                    # Відображаємо карту
                    image_buffer = BytesIO()
                    map_image.save(image_buffer, format="PNG")

                    st.image(
                        image_buffer.getvalue(),
                        caption="Filtered Airbnb Listings in New York City",
                        use_container_width=True
                    )

                except requests.exceptions.RequestException as error:
                    st.error(f"Could not load listings: {error}")

if page == "Data Management" and api_connected:
    st.subheader("Manage Airbnb Listings")

    # Три вкладки для керування оголошеннями
    add_tab, update_tab, delete_tab = st.tabs([
        "Add Listing",
        "Update Listing",
        "Delete Listing"
    ])

    # --------------------------------------------------
    # ADD LISTING
    # --------------------------------------------------
    with add_tab:
        st.subheader("Add a New Listing")

        with st.form("add_listing_form"):
            name = st.text_input("Listing Name")
            host_id = st.number_input("Host ID", min_value=1, step=1)
            host_name = st.text_input("Host Name")

            neighbourhood_group = st.selectbox(
                "Borough",
                ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
            )

            neighbourhood = st.text_input("Neighbourhood")

            latitude = st.number_input(
                "Latitude",
                min_value=-90.0,
                max_value=90.0,
                value=40.7128,
                format="%.6f"
            )

            longitude = st.number_input(
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                value=-74.0060,
                format="%.6f"
            )

            room_type = st.selectbox(
                "Room Type",
                ["Entire home/apt", "Private room", "Shared room"]
            )

            # Ціна має бути цілим числом відповідно до ListingCreate
            price = st.number_input(
                "Price ($)",
                min_value=0,
                step=1
            )

            minimum_nights = st.number_input(
                "Minimum Nights",
                min_value=1,
                step=1
            )

            number_of_reviews = st.number_input(
                "Number of Reviews",
                min_value=0,
                step=1
            )

            last_review = st.text_input(
                "Last Review (YYYY-MM-DD)",
                placeholder="2019-06-15"
            )

            reviews_per_month = st.text_input(
                "Reviews per Month (optional)"
            )

            # Модель ListingCreate дозволяє значення від 0
            calculated_host_listings_count = st.number_input(
                "Host Listings Count",
                min_value=0,
                step=1
            )

            availability_365 = st.number_input(
                "Availability (365 days)",
                min_value=0,
                max_value=365,
                step=1
            )

            add_submitted = st.form_submit_button("Add Listing")

        if add_submitted:
            if (
                not name.strip()
                or not host_name.strip()
                or not neighbourhood.strip()
            ):
                st.warning("Please fill in all required text fields.")

            else:
                try:
                    # Якщо поле порожнє, передаємо None
                    reviews_value = (
                        float(reviews_per_month)
                        if reviews_per_month.strip()
                        else None
                    )

                    new_listing = {
                        "name": name.strip(),
                        "host_id": int(host_id),
                        "host_name": host_name.strip(),
                        "neighbourhood_group": neighbourhood_group,
                        "neighbourhood": neighbourhood.strip(),
                        "latitude": latitude,
                        "longitude": longitude,
                        "room_type": room_type,
                        "price": int(price),
                        "minimum_nights": int(minimum_nights),
                        "number_of_reviews": int(number_of_reviews),
                        "last_review": last_review.strip() or None,
                        "reviews_per_month": reviews_value,
                        "calculated_host_listings_count": int(
                            calculated_host_listings_count
                        ),
                        "availability_365": int(availability_365)
                    }

                    response = requests.post(
                        f"{API_URL}/api/listings",
                        json=new_listing,
                        timeout=10
                    )

                    response.raise_for_status()
                    st.success("Listing added successfully!")

                except ValueError:
                    st.error("Reviews per Month must be a number.")

                except requests.exceptions.HTTPError:
                    st.error(f"Could not add listing: {response.text}")

                except requests.exceptions.RequestException as error:
                    st.error(f"Connection error: {error}")

    # --------------------------------------------------
    # UPDATE LISTING
    # --------------------------------------------------
    with update_tab:
        st.subheader("Update an Existing Listing")

        with st.form("update_listing_form"):
            listing_id = st.number_input(
                "Listing ID",
                min_value=1,
                step=1,
                key="update_listing_id"
            )

            st.write("Fill in only the fields you want to change.")

            update_name = st.text_input("New Listing Name")

            update_price = st.text_input("New Price")

            update_room_type = st.selectbox(
                "New Room Type",
                ["", "Entire home/apt", "Private room", "Shared room"]
            )

            update_minimum_nights = st.text_input("New Minimum Nights")

            update_availability = st.text_input(
                "New Availability (365 days)"
            )

            update_submitted = st.form_submit_button("Update Listing")

        if update_submitted:
            update_data = {}
            validation_error = False

            if update_name.strip():
                update_data["name"] = update_name.strip()

            if update_price.strip():
                try:
                    update_data["price"] = int(update_price)
                except ValueError:
                    st.error("Price must be a whole number.")
                    validation_error = True

            if update_room_type:
                update_data["room_type"] = update_room_type

            if update_minimum_nights.strip():
                try:
                    update_data["minimum_nights"] = int(
                        update_minimum_nights
                    )
                except ValueError:
                    st.error("Minimum Nights must be an integer.")
                    validation_error = True

            if update_availability.strip():
                try:
                    update_data["availability_365"] = int(
                        update_availability
                    )
                except ValueError:
                    st.error("Availability must be an integer.")
                    validation_error = True

            # Надсилаємо запит лише тоді, коли всі введені значення коректні
            if not validation_error:
                if update_data:
                    try:
                        response = requests.patch(
                            f"{API_URL}/api/listings/{int(listing_id)}",
                            json=update_data,
                            timeout=10
                        )

                        response.raise_for_status()
                        st.success("Listing updated successfully!")

                    except requests.exceptions.HTTPError:
                        st.error(f"Could not update listing: {response.text}")

                    except requests.exceptions.RequestException as error:
                        st.error(f"Connection error: {error}")

                else:
                    st.warning("Enter at least one field to update.")

    # --------------------------------------------------
    # DELETE LISTING
    # --------------------------------------------------
    with delete_tab:
        st.subheader("Delete an Existing Listing")

        with st.form("delete_listing_form"):
            delete_listing_id = st.number_input(
                "Listing ID to Delete",
                min_value=1,
                step=1,
                key="delete_listing_id"
            )

            delete_submitted = st.form_submit_button("Delete Listing")

        if delete_submitted:
            try:
                response = requests.delete(
                    f"{API_URL}/api/listings/{int(delete_listing_id)}",
                    timeout=10
                )

                response.raise_for_status()
                st.success("Listing deleted successfully!")

            except requests.exceptions.HTTPError:
                st.error(f"Could not delete listing: {response.text}")

            except requests.exceptions.RequestException as error:
                st.error(f"Connection error: {error}")


# PRICE PREDICTION PAGE
elif page == "Price Prediction":

    st.title("Airbnb Price Prediction")

    st.markdown("""
    Use the form below to enter the characteristics of an Airbnb listing
    and estimate its nightly rental price.
    """)

    # Завантажуємо доступні категорії з датасету
    try:
        options = load_prediction_options()

        # Обираємо район міста
        boroughs = sorted(
            options["neighbourhood_group"].dropna().unique()
        )

        selected_borough = st.selectbox(
            "Borough",
            boroughs
        )

        # Залежно від району формуємо список neighbourhood
        neighbourhoods = sorted(
            options.loc[
                options["neighbourhood_group"] == selected_borough,
                "neighbourhood"
            ].dropna().unique()
        )

        selected_neighbourhood = st.selectbox(
            "Neighbourhood",
            neighbourhoods
        )

        # Автоматично визначаємо координати вибраного мікрорайону
        neighbourhood_data = options.loc[
            (options["neighbourhood_group"] == selected_borough) &
            (options["neighbourhood"] == selected_neighbourhood)
        ]

        latitude = neighbourhood_data["latitude"].mean()
        longitude = neighbourhood_data["longitude"].mean()

        # Обираємо тип житла
        room_types = sorted(
            options["room_type"].dropna().unique()
        )

        selected_room_type = st.selectbox(
            "Room Type",
            room_types
        )

        st.subheader("Listing Characteristics")

        # Поля для введення числових характеристик
        col1, col2 = st.columns(2)

        with col1:
            minimum_nights = st.number_input(
                "Minimum Nights",
                min_value=1,
                value=1,
                step=1
            )

            number_of_reviews = st.number_input(
                "Number of Reviews",
                min_value=0,
                value=10,
                step=1
            )

            reviews_per_month = st.number_input(
                "Reviews per Month",
                min_value=0.0,
                value=1.0,
                step=0.1
            )

        with col2:
            calculated_host_listings_count = st.number_input(
                "Host Listings Count",
                min_value=1,
                value=1,
                step=1
            )

            availability_365 = st.number_input(
                "Availability (365 days)",
                min_value=0,
                max_value=365,
                value=180,
                step=1
            )

        # Формуємо таблицю з характеристиками оголошення
        input_data = pd.DataFrame([{
            "neighbourhood_group": selected_borough,
            "neighbourhood": selected_neighbourhood,
            "latitude": latitude,
            "longitude": longitude,
            "room_type": selected_room_type,
            "minimum_nights": minimum_nights,
            "number_of_reviews": number_of_reviews,
            "reviews_per_month": reviews_per_month,
            "calculated_host_listings_count": calculated_host_listings_count,
            "availability_365": availability_365
        }])

        st.divider()

        # Запускаємо прогнозування після натискання кнопки
        if st.button("Predict Price", type="primary"):

            try:
                model, preprocessor = load_ml_artifacts()

                # Підготовка введених даних
                prepared_data = preprocessor.transform(input_data)

                # Отримання прогнозу
                prediction = model.predict(prepared_data)[0]

                st.success("Prediction completed!")

                st.metric(
                    label="Predicted Nightly Price",
                    value=f"${prediction:,.2f}"
                )

            except Exception as error:
                st.error(f"Unable to generate prediction: {error}")

    except Exception as error:
        st.error(f"Unable to load prediction options: {error}")

    st.info("""
    **Important:** This prediction is based on the NYC Airbnb dataset
    from 2019. It is an educational estimate, not a current market price
    or a seasonal price forecast.
    """)

# ABOUT PAGE
elif page == "About":

    st.title("About NYC Airbnb Market Analytics")

    st.markdown("""
    ## About the Project

    This project explores the Airbnb rental market in New York City
    using data analysis, visualization, and an interactive web application.

    The main goal is to identify market trends, compare accommodation
    prices across boroughs, and explore the distribution of different
    accommodation types.

    ## Dataset

    The project uses the **New York City Airbnb Open Data (2019)**
    dataset published on Kaggle.

    - Original dataset: 48,895 listings
    - Geographic coverage: 5 NYC boroughs
    - Accommodation categories: 3 room types
    - Data format: CSV

    [View the dataset on Kaggle](https://www.kaggle.com/datasets/dgomonov/new-york-city-airbnb-open-data)

    ## Data Analysis

    The project includes:

    - Distribution of Airbnb listings across NYC boroughs.
    - Average accommodation prices by borough.
    - Price comparison across room types.
    - Analysis of listing availability.
    - Relationship between prices and number of reviews.
    - Interactive geographical exploration of listings.

    ## Application Features

    - Market overview with key performance indicators.
    - Interactive analytics and charts.
    - Listing search and filtering.
    - Interactive map with borough and room type filters.
    - Add, update, and delete listing records through the API.

    ## Project Purpose

    This project was developed as a practical demonstration
    of Python programming, data analysis, database management,
    API development, and interactive dashboard creation.
    """)

    st.divider()

    st.caption(
        "NYC Airbnb Market Analytics | Educational Data Analysis Project"
    )

    st.markdown(
        "<div style='text-align: center; color: gray;'>"
        "<b>Developed by Kateryna Fomichova</b><br>"
        "2026"
        "</div>",
        unsafe_allow_html=True
    )