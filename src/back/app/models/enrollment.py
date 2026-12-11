from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Enrollment(Base):
    """수강 신청 (수강생 1명 x 기수 1개)."""

    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("cohort_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cohort_id: Mapped[int] = mapped_column(ForeignKey("cohorts.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
