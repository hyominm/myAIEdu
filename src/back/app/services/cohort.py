from app.models import Cohort
from app.repositories.cohort import CohortRepository
from app.repositories.enrollment import EnrollmentRepository


class CohortService:
    def __init__(self, cohorts: CohortRepository, enrollments: EnrollmentRepository) -> None:
        self.cohorts = cohorts
        self.enrollments = enrollments

    def list_open_with_remaining(self) -> list[tuple[Cohort, int]]:
        """모집 중인 기수와 잔여 인원(정원 - 신청 인원, 0 미만은 0)의 짝을 돌려줍니다."""
        result = []
        for cohort in self.cohorts.list_open():
            taken = self.enrollments.count_by_cohort(cohort.id)
            result.append((cohort, max(cohort.capacity - taken, 0)))
        return result
