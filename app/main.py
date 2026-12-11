from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.database import Base, SessionLocal, engine, get_db
from app.schemas import EnrollmentIn
from app.seed import seed
from app.services import EnrollmentError, active_count, enroll

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="myAIEdu", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/curriculum")
def get_curriculum(db: Session = Depends(get_db)):
    weeks = db.scalars(
        select(models.CurriculumWeek).order_by(models.CurriculumWeek.week_no)
    ).all()
    return [
        {
            "week_no": w.week_no,
            "topic": w.topic,
            "description": w.description,
            "deliverable": w.deliverable,
        }
        for w in weeks
    ]


@app.get("/api/cohorts")
def get_cohorts(db: Session = Depends(get_db)):
    cohorts = db.scalars(
        select(models.Cohort).where(models.Cohort.status == "open")
    ).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "start_date": c.start_date.isoformat() if c.start_date else None,
            "price": c.price,
            "capacity": c.capacity,
            "remaining": max(c.capacity - active_count(db, c.id), 0),
        }
        for c in cohorts
    ]


@app.post("/api/enrollments", status_code=201)
def create_enrollment(data: EnrollmentIn, db: Session = Depends(get_db)):
    try:
        enrollment = enroll(db, data)
    except EnrollmentError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"message": "신청이 완료되었습니다.", "enrollment_id": enrollment.id}
