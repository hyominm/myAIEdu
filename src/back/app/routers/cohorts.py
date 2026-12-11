from fastapi import APIRouter, Depends

from app.dependencies import get_cohort_service
from app.schemas.cohort import CohortOut
from app.services.cohort import CohortService

router = APIRouter(prefix="/api", tags=["cohorts"])


@router.get("/cohorts", response_model=list[CohortOut])
def list_open_cohorts(service: CohortService = Depends(get_cohort_service)):
    return [
        CohortOut(
            id=cohort.id,
            name=cohort.name,
            start_date=cohort.start_date,
            price=cohort.price,
            capacity=cohort.capacity,
            remaining=remaining,
        )
        for cohort, remaining in service.list_open_with_remaining()
    ]
