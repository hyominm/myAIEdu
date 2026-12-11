from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CurriculumWeek(Base):
    """8주 커리큘럼 (주차별 주제와 산출물)."""

    __tablename__ = "curriculum_weeks"

    id: Mapped[int] = mapped_column(primary_key=True)
    week_no: Mapped[int] = mapped_column(Integer, unique=True)
    topic: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    deliverable: Mapped[str] = mapped_column(String(200), default="")


class Cohort(Base):
    """기수. 정원과 수강료는 기획서 확정 전이라 설정값으로 입력합니다."""

    __tablename__ = "cohorts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    capacity: Mapped[int] = mapped_column(Integer)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="open")


class Student(Base):
    """수강생. 휴대폰 번호를 중복 판단 기준으로 씁니다."""

    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30))
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    age_group: Mapped[str] = mapped_column(String(10))
    persona: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Enrollment(Base):
    """수강 신청 (수강생 1명 x 기수 1개)."""

    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("cohort_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cohort_id: Mapped[int] = mapped_column(ForeignKey("cohorts.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
