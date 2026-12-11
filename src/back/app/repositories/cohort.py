from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Cohort


class CohortRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, cohort_id: int) -> Cohort | None:
        return self.db.get(Cohort, cohort_id)

    def list_open(self) -> list[Cohort]:
        return list(
            self.db.scalars(select(Cohort).where(Cohort.status == "open")).all()
        )
