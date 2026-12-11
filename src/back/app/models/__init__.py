"""ORM 모델. 여기서 모두 import해야 Base.metadata에 테이블이 등록됩니다."""

from app.models.cohort import Cohort
from app.models.curriculum import CurriculumWeek
from app.models.enrollment import Enrollment
from app.models.student import Student

__all__ = ["Cohort", "CurriculumWeek", "Enrollment", "Student"]
