import pandas as pd

from app.services import avg_age, avg_bmi, count_diagnosis

def test_avg_age():
    data = pd.DataFrame({'Age': [60, 70, 80]})
    assert avg_age(data['Age']) == 70   

def test_avg_bmi():
    data = pd.DataFrame({'BMI': [20, 25, 30]})
    assert avg_bmi(data['BMI']) == 25   

def test_count_diagnosis():
    data = pd.DataFrame({'Diagnosis': [0, 1, 0, 1, 1]})
    assert count_diagnosis(data['Diagnosis']) == 3


