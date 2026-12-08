-- Домашнє завдання 7: запити до бази моєї програми
-- Програма: Alzheimer's Disease: Risk Factors Analysis
-- База: my_app.db
-- Над кожним запитом: що питаємо і що вийшло (коротко, 1–2 рядки результату).

-- ===== C1. Три SELECT з WHERE, ORDER BY або LIMIT =====

-- 1) Питання: Які пацієнти старші за 75 років?
--    Результат: Знайдено 140 записів. Дані відсортовано за віком за спаданням.
    SELECT PatientID, Age, Gender 
    FROM patients
    WHERE Age>75
    ORDER BY Age Desc, Gender;

-- 2) Питання: Які 10 пацієнтів мають найвищі показники BMI серед значень понад 25?
--    Результат: Отримано 10 записів, відсортованих за BMI за спаданням, а за 
--    однакового BMI — за PatientID за зростанням.
    SELECT PatientID, BMI, MMSE
    FROM health_metrics
    WHERE BMI > 25
    ORDER BY BMI DESC, PatientID ASC
    LIMIT 10;


-- 3) Питання: У яких пацієнтів якість сну становить 5 або менше?
--    Результат: Знайдено 105 записів. Дані відсортовано за якістю сну від найнижчої до найвищої.
    SELECT PatientID, SleepQuality
    FROM lifestyle
    WHERE SleepQuality <= 5
    ORDER BY SleepQuality ASC, PatientID; 


-- ===== C2. Два JOIN =====

-- 4) INNER JOIN. Питання: Які пацієнти старші за 80 років є курцями?
--    Результат: Знайдено 30 пацієнтів. Дані відсортовано за віком за спаданням.
    SELECT a.PatientID, a.Age, l.PhysicalActivity, l.SleepQuality
    FROM patients a
    INNER JOIN lifestyle l
    ON a.PatientID = l.PatientID
    WHERE a.Age > 80
    AND l.Smoking = 1
    ORDER BY a.Age DESC, a.PatientID;


-- 5) LEFT JOIN. Питання: Чи є пацієнти з діагнозом 1, для яких відсутній запис 
--    із показниками здоров'я?
--    Результат: Не знайдено таких пацієнтів. Усі пацієнти з діагнозом 1 мають 
--    відповідні записи в health_metrics.
    SELECT a.PatientID, h.BMI, h.MMSE
    FROM patients a
    LEFT JOIN health_metrics h
    ON a.PatientID = h.PatientID
    WHERE a.Diagnosis = 1
    AND h.PatientID IS NULL;



-- ===== C3. Агрегати і GROUP BY =====

-- 6) GROUP BY. Питання: Яка кількість пацієнтів і який середній вік у групах за статтю та діагнозом?
--    Результат:
--    Gender 0, Diagnosis 0: 88 пацієнтів, середній вік 73 роки.
--    Gender 0, Diagnosis 1: 67 пацієнтів, середній вік 76 років.
--    Gender 1, Diagnosis 0: 81 пацієнт, середній вік 72 роки.
--    Gender 1, Diagnosis 1: 64 пацієнти, середній вік 79 років.
    SELECT Gender, Diagnosis,
        COUNT(Gender) as cnt
        ,ROUND(AVG(Age),0) as avg_age
    FROM patients
    GROUP BY Gender, Diagnosis;


-- 7) GROUP BY + HAVING. Питання: Який середній BMI у групах курців і некурців? Показати лише групи із середнім BMI понад 25.
--    Результат: Smoking 0 — 218 пацієнтів, середній BMI 27.21.
--    Smoking 1 — 82 пацієнти, середній BMI 27.40.
    SELECT l.Smoking
        ,COUNT(l.Smoking) AS cnt_smoking
        ,ROUND(AVG(h.BMI),2) AS avg_bmi
    FROM lifestyle l
    JOIN health_metrics h
    ON l.PatientID = h.PatientID
    GROUP BY l.Smoking
    HAVING avg_bmi > 25;

