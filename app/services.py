from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Cohort, Enrollment, Student
from app.schemas import EnrollmentIn


class EnrollmentError(Exception):
    """사용자에게 그대로 보여줄 수 있는 신청 실패 사유."""


def active_count(db: Session, cohort_id: int) -> int:
    """기수의 현재 신청 인원 수."""
    count = db.scalar(
        select(func.count()).select_from(Enrollment).where(Enrollment.cohort_id == cohort_id)
    )
    return count or 0


def enroll(db: Session, data: EnrollmentIn) -> Enrollment:
    cohort = db.get(Cohort, data.cohort_id)
    if cohort is None or cohort.status != "open":
        raise EnrollmentError("모집 중인 기수가 아닙니다.")

    if active_count(db, cohort.id) >= cohort.capacity:
        raise EnrollmentError("정원이 마감되었습니다.")

    student = db.scalar(select(Student).where(Student.phone == data.phone))
    if student is None:
        student = Student(
            name=data.name,
            phone=data.phone,
            age_group=data.age_group,
            persona=data.persona,
        )
        db.add(student)
        db.flush()  # student.id 확보
    else:
        duplicate = db.scalar(
            select(Enrollment).where(
                Enrollment.cohort_id == cohort.id,
                Enrollment.student_id == student.id,
            )
        )
        if duplicate is not None:
            raise EnrollmentError("이미 이 기수에 신청하셨습니다.")

    enrollment = Enrollment(
        cohort_id=cohort.id,
        student_id=student.id,
        enrolled_at=datetime.now(),
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment
