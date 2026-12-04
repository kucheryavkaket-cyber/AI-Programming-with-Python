import streamlit as st
import pandas as pd
import plotly.express as px
from app.services import avg_age, avg_bmi,check_age
from app.exceptions import InvalidAgeError
from app.data_loader import load_data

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


# Завантаження даних
try:
    df = load_data()
except FileNotFoundError as error:
    st.error(f"Не вдалося завантажити файл із даними. {error}")
    st.stop()

# Перевірка віку
try:
    check_age(df["Age"])
except InvalidAgeError as e:
    st.error(f"Помилка перевірки віку: {e}")
    st.stop()


# Бічне меню
st.sidebar.title("Навігація")

page = st.sidebar.radio(
    "Оберіть розділ:",
    ["Огляд", "Аналітика", "Калькулятор", "Дані пацієнтів"]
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

if filtered_df.empty:
    st.warning("За вибраними фільтрами записів не знайдено.")
    st.stop()


if page == "Огляд":

    st.subheader("Інформація про набір даних")
    st.write("Кількість записів", df.shape[0])
    st.write("Кількість показників", df.shape[1])

    st.subheader("Загальний огляд")

    left, right = st.columns(2)
    left.metric("Усього пацієнтів", filtered_df.shape[0])
    left.metric("Середній BMI", round(avg_bmi(filtered_df['BMI']), 1))

    right.metric("Середній вік", int(round(avg_age(filtered_df['Age']))))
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

    avg_age_0 = avg_age(group_0['Age'])
    avg_age_1 = avg_age(group_1['Age'])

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
    avg_bmi_0 = avg_bmi(group_0['BMI'])
    avg_bmi_1 = avg_bmi(group_1['BMI'])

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
        total = filtered_df.shape[0]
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


 

elif page == "Дані пацієнтів":
    st.subheader("Дані пацієнтів")
    st.write("Кількість записів:", filtered_df.shape[0])
    st.dataframe(filtered_df)