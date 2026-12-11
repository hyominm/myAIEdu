from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import AlreadyEnrolledError, CohortFullError, CohortNotOpenError
from app.models import Enrollment, Student
from app.repositories.cohort import CohortRepository
from app.repositories.enrollment import EnrollmentRepository
from app.repositories.student import StudentRepository


@dataclass(frozen=True)
class EnrollmentCommand:
    """서비스 계층이 받는 신청 정보. HTTP 스키마(EnrollmentIn)를 직접 받지 않습니다."""

    cohort_id: int
    name: str
    phone: str  # 라우터에서 이미 숫자만 남긴 값
    age_group: str
    persona: str


class EnrollmentService:
    """수강 신청 유스케이스. 규칙 순서: 기수 상태 -> 정원 -> 수강생 찾기/만들기 -> 중복 -> 저장."""

    def __init__(
        self,
        db: Session,
        cohorts: CohortRepository,
        students: StudentRepository,
        enrollments: EnrollmentRepository,
    ) -> None:
        self.db = db  # 트랜잭션 경계(커밋/롤백)는 서비스가 소유합니다.
        self.cohorts = cohorts
        self.students = students
        self.enrollments = enrollments

    def enroll(self, command: EnrollmentCommand) -> Enrollment:
        cohort = self.cohorts.get(command.cohort_id)
        if cohort is None or cohort.status != "open":
            raise CohortNotOpenError()

        if self.enrollments.count_by_cohort(cohort.id) >= cohort.capacity:
            raise CohortFullError()

        student = self.students.find_by_phone(command.phone)
        if student is None:
            student = self.students.add(
                Student(
                    name=command.name,
                    phone=command.phone,
                    age_group=command.age_group,
                    persona=command.persona,
                )
            )
        elif self.enrollments.exists(cohort.id, student.id):
            raise AlreadyEnrolledError()

        enrollment = self.enrollments.add(
            Enrollment(cohort_id=cohort.id, student_id=student.id, enrolled_at=datetime.now())
        )
        self.db.commit()
        self.db.refresh(enrollment)
        return enrollment
