import streamlit as st
import pandas as pd
import plotly.express as px
import requests

st.set_page_config(
    page_title="Alzheimer's Disease Dashboard",
    layout="wide"
)

st.title("Alzheimer's Disease: Risk Factors Analysis")


st.write(
    "Навчальний проєкт для аналізу факторів, "
    "пов'язаних із діагнозом хвороби Альцгеймера."
)

st.info(
    "Увага! Використовуються синтетичні навчальні дані, "
    "а не реальні медичні записи."
)

# Завантаження даних через FastAPI
try:
    response = requests.get("http://127.0.0.1:8000/api/patients")
    response.raise_for_status()
    df = pd.DataFrame(response.json())

except requests.exceptions.RequestException as error:
    st.error(f"Не вдалося отримати дані з API: {error}")
    st.stop()

# Бічне меню
st.sidebar.title("Навігація")

page = st.sidebar.radio(
    "Оберіть розділ:",
    ["Огляд", "Аналітика", "Калькулятор", "Дані пацієнтів", "Керування даними"]
)

diagnosis_filter = st.sidebar.selectbox(
    "Оберіть діагноз:",
    ["Усі", "Без діагнозу", "Із діагнозом"]
)

gender_filter = st.sidebar.selectbox(
    "Оберіть стать:",
    ["Усі", "Жіноча", "Чоловіча"]
)

filtered_df = df.copy()

if diagnosis_filter == "Без діагнозу":
    filtered_df = filtered_df[filtered_df["Diagnosis"] == 0]
elif diagnosis_filter == "Із діагнозом":
    filtered_df = filtered_df[filtered_df["Diagnosis"] == 1]

if gender_filter == "Жіноча":
    filtered_df = filtered_df[filtered_df["Gender"] == 0]
elif gender_filter == "Чоловіча":
    filtered_df = filtered_df[filtered_df["Gender"] == 1]

if page in ["Огляд", "Аналітика", "Дані пацієнтів"] and filtered_df.empty:
    st.warning("За вибраними фільтрами записів не знайдено.")
    st.stop()


if page == "Огляд":

    st.subheader("Інформація про набір даних")
    st.write("Кількість записів", df.shape[0])
    st.write("Кількість показників", df.shape[1])

    st.subheader("Загальний огляд")

    left, right = st.columns(2)
    left.metric("Усього пацієнтів", filtered_df.shape[0])
    left.metric("Середній BMI", round(filtered_df["BMI"].mean(), 1))

    right.metric("Середній вік", int(round(filtered_df["Age"].mean())))
    right.metric("Кількість із діагнозом", filtered_df[filtered_df['Diagnosis'] == 1].shape[0])

    # Діаграма розподілу пацієнтів за діагнозом
    count_0 = filtered_df[filtered_df['Diagnosis'] == 0].shape[0]
    count_1 = filtered_df[filtered_df['Diagnosis'] == 1].shape[0]

    diagnosis_data = pd.DataFrame({
        "Diagnosis": ["Без діагнозу", "Із діагнозом"],
        "Count": [count_0, count_1]
    })

    fig = px.pie(
        diagnosis_data,
        names="Diagnosis",
        values="Count",
        title="Розподіл пацієнтів за діагнозом"
    )
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),
        margin=dict(l=20, r=20, t=40, b=20),
        width=640
    )
    st.plotly_chart(fig)




elif page == "Аналітика":
    st.subheader("Аналітика")

    left, right = st.columns(2)

    #Середній вік за групами діагнозу
    group_0 = filtered_df[filtered_df['Diagnosis'] == 0]
    group_1 = filtered_df[filtered_df['Diagnosis'] == 1]

    avg_age_0 = group_0["Age"].mean()
    avg_age_1 = group_1["Age"].mean()

    age_data = pd.DataFrame({
        "Група": ["Без діагнозу", "Із діагнозом"],
        "Середній вік": [round(avg_age_0, 1), round(avg_age_1, 1)]
    })

    fig_age = px.bar(
        age_data,
        x="Група",
        y="Середній вік",
        title="Середній вік за групами діагнозу"
    )

    fig_age.update_traces(width=0.3)

    left.plotly_chart(fig_age, use_container_width=True)
    left.metric("Середній вік без діагнозу", round(avg_age_0, 1))
    left.metric("Середній вік із діагнозом", round(avg_age_1, 1))

    # Середній BMI за групами діагнозу
    avg_bmi_0 = group_0["BMI"].mean()
    avg_bmi_1 = group_1["BMI"].mean()

    bmi_data = pd.DataFrame({
        "Група": ["Без діагнозу", "Із діагнозом"],
        "Середній BMI": [round(avg_bmi_0, 1), round(avg_bmi_1, 1)]
    })

    fig_bmi = px.bar(
        bmi_data,
        x="Група",
        y="Середній BMI",
        title="Середній BMI за групами діагнозу"
    )

    fig_bmi.update_traces(width=0.3)

    right.plotly_chart(fig_bmi, use_container_width=True)
    right.metric("Середній BMI без діагнозу", round(avg_bmi_0, 1))
    right.metric("Середній BMI із діагнозом", round(avg_bmi_1, 1))

elif page == "Калькулятор":
    st.subheader("Калькулятор показників")

    left, right = st.columns(2)

    age = left.number_input(
        "Введіть вік:",
        min_value=60,
        max_value=90,
        value=70
    )

    smoking = right.selectbox(
        "Чи курить людина?",
        ["Ні", "Так"]
    )

    if st.button("Розрахувати"):

        smoking_value = 1 if smoking == "Так" else 0
        similar_df = df[
            (df["Age"].between(age - 5, age + 5)) &
            (df["Smoking"] == smoking_value)
        ]
        total = similar_df.shape[0]
        diagnosis_count = similar_df[similar_df["Diagnosis"] == 1].shape[0]
        if total > 0:
            percentage = diagnosis_count / total * 100
        else:
            percentage = None
        st.metric("Кількість схожих записів", total)
        if 0 < total < 10:
            st.warning("Знайдено мало записів. Результат може бути нестабільним.")
        if percentage is not None:
            st.metric("Частка записів із Diagnosis = 1", f"{percentage:.1f}%")
        else:
            st.warning("За заданими параметрами записів не знайдено.")


if page == "Дані пацієнтів":
    st.subheader("Дані пацієнтів")
    st.write("Кількість записів:", filtered_df.shape[0])
    st.dataframe(filtered_df)


elif page == "Керування даними":
    st.header("Керування даними пацієнтів")
    st.subheader("Додати нового пацієнта")

    with st.form("add_patient_form"):
        patient_id = st.number_input("Patient ID", min_value=1, step=1)
        age = st.number_input("Age", min_value=1, max_value=120, value=60)
        bmi = st.number_input("BMI", min_value=0.1, max_value=100.0, value=25.0)
        mmse = st.number_input("MMSE", min_value=0.0, max_value=30.0, value=20.0)

        diagnosis = st.selectbox("Diagnosis", [0, 1])
        gender = st.selectbox("Gender", [0, 1])
        smoking = st.selectbox("Smoking", [0, 1])

        physical_activity = st.number_input(
            "Physical Activity", min_value=0, step=1
        )
        sleep_quality = st.number_input(
            "Sleep Quality", min_value=0, max_value=10, value=5
        )

        col1, col2 = st.columns([1, 2])

        with col1:
            submitted = st.form_submit_button("Додати пацієнта")

        with col2:
            if "success_message" in st.session_state:
                st.success(st.session_state["success_message"])
                del st.session_state["success_message"]

    if submitted:
        patient_data = {
            "PatientID": int(patient_id),
            "Age": int(age),
            "BMI": bmi,
            "MMSE": mmse,
            "Diagnosis": diagnosis,
            "Gender": gender,
            "Smoking": smoking,
            "PhysicalActivity": int(physical_activity),
            "SleepQuality": sleep_quality
        }

        try:
            response = requests.post(
                "http://127.0.0.1:8000/api/patients",
                json=patient_data
            )
            response.raise_for_status()
            st.session_state["success_message"] = "Пацієнта успішно додано!"
            st.rerun()

        except requests.exceptions.HTTPError:
            st.error(f"Помилка API: {response.text}")

        except requests.exceptions.RequestException as error:
            st.error(f"Не вдалося надіслати дані: {error}")

    st.divider()
    st.subheader("Редагувати дані пацієнта")
    patient_ids = df["PatientID"].tolist()

    selected_id = st.selectbox(
        "Оберіть Patient ID:",
        patient_ids
    )
    selected_patient = df[df["PatientID"] == selected_id].iloc[0]

    with st.form("edit_patient_form"):
        age = st.number_input(
            "Age",
            min_value=1,
            max_value=120,
            value=int(selected_patient["Age"])
        )

        bmi = st.number_input(
            "BMI",
            min_value=0.1,
            max_value=100.0,
            value=float(selected_patient["BMI"])
        )

        mmse = st.number_input(
            "MMSE",
            min_value=0.0,
            max_value=30.0,
            value=float(selected_patient["MMSE"])
        )

        diagnosis = st.selectbox(
            "Diagnosis", [0, 1],
            index=int(selected_patient["Diagnosis"])
        )

        gender = st.selectbox(
            "Gender", [0, 1],
            index=int(selected_patient["Gender"])
        )

        smoking = st.selectbox(
            "Smoking", [0, 1],
            index=int(selected_patient["Smoking"])
        )

        physical_activity = st.number_input(
            "Physical Activity",
            min_value=0,
            value=int(selected_patient["PhysicalActivity"])
        )

        sleep_quality = st.number_input(
            "Sleep Quality",
            min_value=0,
            max_value=10,
            value=int(selected_patient["SleepQuality"])
        )

        col1, col2 = st.columns([1, 2])

        with col1:
            update_submitted = st.form_submit_button("Зберегти зміни")

        with col2:
            if "update_message" in st.session_state:
                st.success(st.session_state["update_message"])
                del st.session_state["update_message"]

    if update_submitted:
        updated_data = {
            "Age": int(age),
            "BMI": bmi,
            "MMSE": mmse,
            "Diagnosis": diagnosis,
            "Gender": gender,
            "Smoking": smoking,
            "PhysicalActivity": int(physical_activity),
            "SleepQuality": int(sleep_quality)
        }

        try:
            response = requests.put(
                f"http://127.0.0.1:8000/api/patients/{selected_id}",
                json=updated_data
            )
            response.raise_for_status()
            st.session_state["update_message"] = "Дані пацієнта успішно оновлено!"
            st.rerun()

        except requests.exceptions.HTTPError:
            st.error(f"Помилка API: {response.text}")

        except requests.exceptions.RequestException as error:
            st.error(f"Не вдалося оновити дані: {error}")

    st.divider()
    st.subheader("Видалити пацієнта")
    delete_id = st.selectbox(
        "Оберіть Patient ID для видалення:",
        patient_ids,
        key="delete_patient_id"
    )

    col1, col2 = st.columns([1, 2])

    with col1:
        delete_submitted = st.button("Видалити пацієнта")

    with col2:
        if "delete_message" in st.session_state:
            st.success(st.session_state["delete_message"])
            del st.session_state["delete_message"]

    if delete_submitted:
        try:
            response = requests.delete(
                f"http://127.0.0.1:8000/api/patients/{delete_id}"
            )
            response.raise_for_status()
            st.session_state["delete_message"] = "Пацієнта успішно видалено!"
            st.rerun()

        except requests.exceptions.HTTPError:
            st.error(f"Помилка API: {response.text}")

        except requests.exceptions.RequestException as error:
            st.error(f"Не вдалося видалити пацієнта: {error}")