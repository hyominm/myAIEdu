from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CurriculumWeek


class CurriculumRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_ordered(self) -> list[CurriculumWeek]:
        return list(
            self.db.scalars(select(CurriculumWeek).order_by(CurriculumWeek.week_no)).all()
        )
