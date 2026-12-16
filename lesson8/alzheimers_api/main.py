from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import sqlite3 as sql
import logging
from pydantic import BaseModel, Field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "alzheimers.db"
LOG_PATH = BASE_DIR / "api.log"

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

def get_db():
    conn = sql.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()

def get_patients(conn):
    conn.row_factory = sql.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM patients ORDER BY PatientID ASC")
    patients = cursor.fetchall()

    return [dict(row) for row in patients]

class PatientCreate(BaseModel):
    PatientID: int
    Age: int = Field(ge=1, le=120)
    BMI: float = Field(gt=0, le=100)
    MMSE: float = Field(ge=0, le=30)
    Diagnosis: int = Field(ge=0, le=1)
    Gender: int = Field(ge=0, le=1)
    Smoking: int = Field(ge=0, le=1)
    PhysicalActivity: int = Field(ge=0)
    SleepQuality: int = Field(ge=0, le=10)

class PatientUpdate(BaseModel):
    Age: int = Field(ge=1, le=120)
    BMI: float = Field(gt=0, le=100)
    MMSE: float = Field(ge=0, le=30)
    Diagnosis: int = Field(ge=0, le=1)
    Gender: int = Field(ge=0, le=1)
    Smoking: int = Field(ge=0, le=1)
    PhysicalActivity: int = Field(ge=0)
    SleepQuality: int = Field(ge=0, le=10)

class PatientPatch(BaseModel):
    Age: int | None = Field(default=None, ge=1, le=120)
    BMI: float | None = Field(default=None, gt=0, le=100)
    MMSE: float | None = Field(default=None, ge=0, le=30)
    Diagnosis: int | None = Field(default=None, ge=0, le=1)
    Gender: int | None = Field(default=None, ge=0, le=1)
    Smoking: int | None = Field(default=None, ge=0, le=1)
    PhysicalActivity: int | None = Field(default=None, ge=0)
    SleepQuality: int | None = Field(default=None, ge=0, le=10)

app = FastAPI(title="Alzheimer's Disease API")

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logging.warning("Validation error: %s", exc.errors())
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )

@app.get("/")
def read_root():
    return {"message": "Alzheimer's Disease API is working"}

@app.get("/api/info")
def read_info():
    return {
        "project": "Alzheimer's Disease Analysis",
        "description": "API for analyzing risk factors associated with Alzheimer's disease.",
        "version": "1.0.0"
    }

@app.get("/api/patients")
def read_patients(conn = Depends(get_db)):
    patients = get_patients(conn)
    logging.info("Retrieved all patients")
    return patients

@app.get("/api/patients/{patient_id}")
def read_patient(patient_id: int, conn = Depends(get_db)):
    conn.row_factory = sql.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM patients WHERE PatientID = ?",
        (patient_id,)
    )
    patient = cursor.fetchone()

    if patient is None:
        logging.warning("Patient with ID %s not found", patient_id)
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    return dict(patient)


@app.post("/api/patients", status_code=201)
def create_patient(patient: PatientCreate, conn = Depends(get_db)):
    # Перевірка наявності ID
    cursor = conn.cursor()
    cursor.execute(
        "SELECT PatientID FROM patients WHERE PatientID = ?",
        (patient.PatientID,)
    )
    existing_patient = cursor.fetchone()

    # Перевірка дубліката
    if existing_patient:
        logging.warning("Patient with ID %s already exists", patient.PatientID)
        raise HTTPException(
            status_code=409,
            detail="Patient with this ID already exists"
        )

    # Додавання нового пацієнта
    cursor.execute(
        """
        INSERT INTO patients (
            PatientID, Age, BMI, MMSE, Diagnosis,
            Gender, Smoking, PhysicalActivity, SleepQuality
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            patient.PatientID,
            patient.Age,
            patient.BMI,
            patient.MMSE,
            patient.Diagnosis,
            patient.Gender,
            patient.Smoking,
            patient.PhysicalActivity,
            patient.SleepQuality
        )
    )
    conn.commit()
    logging.info("Created patient with ID %s", patient.PatientID)
    return {
        "message": "Patient created successfully",
        "PatientID": patient.PatientID
    }

@app.put("/api/patients/{patient_id}")
def update_patient(
    patient_id: int,
    patient: PatientUpdate,
    conn = Depends(get_db)
):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT PatientID FROM patients WHERE PatientID = ?",
        (patient_id,)
    )
    existing_patient = cursor.fetchone()

    if existing_patient is None:
        logging.warning("Patient with ID %s not found for update", patient_id)
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    cursor.execute(
        """
        UPDATE patients
        SET Age = ?, BMI = ?, MMSE = ?, Diagnosis = ?,
            Gender = ?, Smoking = ?, PhysicalActivity = ?,
            SleepQuality = ?
        WHERE PatientID = ?
        """,
        (
            patient.Age,
            patient.BMI,
            patient.MMSE,
            patient.Diagnosis,
            patient.Gender,
            patient.Smoking,
            patient.PhysicalActivity,
            patient.SleepQuality,
            patient_id
        )
    )
    conn.commit()
    logging.info("Updated patient with ID %s", patient_id)
    return {
        "message": "Patient updated successfully",
        "PatientID": patient_id
    }


@app.patch("/api/patients/{patient_id}")
def patch_patient(
    patient_id: int,
    patient: PatientPatch,
    conn = Depends(get_db)
):
    update_data = patient.model_dump(exclude_unset=True)

    if not update_data:
        logging.warning(
            "No fields provided for patient ID %s",
            patient_id
        )
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    cursor = conn.cursor()
    cursor.execute(
        "SELECT PatientID FROM patients WHERE PatientID = ?",
        (patient_id,)
    )
    existing_patient = cursor.fetchone()

    if existing_patient is None:
        logging.warning(
            "Patient with ID %s not found for partial update",
            patient_id
        )
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    set_clause = ", ".join(
        f"{field} = ?" for field in update_data
    )

    values = list(update_data.values())
    values.append(patient_id)

    cursor.execute(
        f"""
        UPDATE patients
        SET {set_clause}
        WHERE PatientID = ?
        """,
        values
    )

    conn.commit()

    logging.info(
        "Partially updated patient with ID %s. Updated fields: %s",
        patient_id,
        ", ".join(update_data.keys())
    )

    return {
        "message": "Patient partially updated successfully",
        "PatientID": patient_id,
        "updated_fields": list(update_data.keys())
    }


@app.delete("/api/patients/{patient_id}", status_code=204)
def delete_patient(patient_id: int, conn = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT PatientID FROM patients WHERE PatientID = ?",
        (patient_id,)
    )
    existing_patient = cursor.fetchone()

    if existing_patient is None:
        logging.warning("Patient with ID %s not found for deletion", patient_id)
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    cursor.execute(
        "DELETE FROM patients WHERE PatientID = ?",
        (patient_id,)
    )
    conn.commit()
    logging.info("Deleted patient with ID %s", patient_id)
    return

@app.exception_handler(Exception)
# записує повідомлення разом із технічною інформацією про виняток (traceback), яка допомагає знайти причину збою.
async def general_exception_handler(request: Request, exc: Exception):
    logging.exception("Unexpected error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )