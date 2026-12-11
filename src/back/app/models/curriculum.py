from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class CurriculumWeek(Base):
    """8주 커리큘럼 (주차별 주제와 산출물)."""

    __tablename__ = "curriculum_weeks"

    id: Mapped[int] = mapped_column(primary_key=True)
    week_no: Mapped[int] = mapped_column(Integer, unique=True)
    topic: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    deliverable: Mapped[str] = mapped_column(String(200), default="")
