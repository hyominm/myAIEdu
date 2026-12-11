from fastapi import APIRouter, Depends

from app.dependencies import get_enrollment_service
from app.schemas.enrollment import EnrollmentCreatedOut, EnrollmentIn
from app.services.enrollment import EnrollmentCommand, EnrollmentService

router = APIRouter(prefix="/api", tags=["enrollments"])

ENROLLMENT_CREATED_MESSAGE = "신청이 완료되었습니다."


@router.post("/enrollments", status_code=201, response_model=EnrollmentCreatedOut)
def create_enrollment(
    data: EnrollmentIn,
    service: EnrollmentService = Depends(get_enrollment_service),
):
    # 업무 규칙 위반(DomainError)은 여기서 잡지 않습니다. app/main.py의 핸들러가 409로 바꿉니다.
    enrollment = service.enroll(
        EnrollmentCommand(
            cohort_id=data.cohort_id,
            name=data.name,
            phone=data.phone,
            age_group=data.age_group,
            persona=data.persona,
        )
    )
    return EnrollmentCreatedOut(
        message=ENROLLMENT_CREATED_MESSAGE,
        enrollment_id=enrollment.id,
    )
