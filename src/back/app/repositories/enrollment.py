from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Enrollment


class EnrollmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def count_by_cohort(self, cohort_id: int) -> int:
        count = self.db.scalar(
            select(func.count()).select_from(Enrollment).where(Enrollment.cohort_id == cohort_id)
        )
        return count or 0

    def exists(self, cohort_id: int, student_id: int) -> bool:
        found = self.db.scalar(
            select(Enrollment.id).where(
                Enrollment.cohort_id == cohort_id,
                Enrollment.student_id == student_id,
            )
        )
        return found is not None

    def add(self, enrollment: Enrollment) -> Enrollment:
        """세션에 넣고 flush합니다. 커밋은 서비스가 합니다."""
        self.db.add(enrollment)
        self.db.flush()
        return enrollment
