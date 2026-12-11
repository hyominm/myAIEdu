"""의존성 조립(Composition Root). 세션 하나를 받아 리포지토리와 서비스를 만듭니다.

라우터는 여기서 만든 서비스만 알면 되고, 리포지토리 생성 방식은 모릅니다.
테스트에서는 app.dependency_overrides로 이 함수들을 바꿔 끼울 수 있습니다.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.cohort import CohortRepository
from app.repositories.curriculum import CurriculumRepository
from app.repositories.enrollment import EnrollmentRepository
from app.repositories.student import StudentRepository
from app.services.cohort import CohortService
from app.services.curriculum import CurriculumService
from app.services.document import DocumentService
from app.services.enrollment import EnrollmentService


def get_curriculum_service(db: Session = Depends(get_db)) -> CurriculumService:
    return CurriculumService(CurriculumRepository(db))


def get_cohort_service(db: Session = Depends(get_db)) -> CohortService:
    return CohortService(CohortRepository(db), EnrollmentRepository(db))


def get_document_service() -> DocumentService:
    # 문서 읽기는 DB를 쓰지 않으므로 세션을 받지 않습니다.
    return DocumentService()


def get_enrollment_service(db: Session = Depends(get_db)) -> EnrollmentService:
    return EnrollmentService(
        db,
        CohortRepository(db),
        StudentRepository(db),
        EnrollmentRepository(db),
    )
