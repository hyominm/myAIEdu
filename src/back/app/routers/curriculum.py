from fastapi import APIRouter, Depends

from app.dependencies import get_curriculum_service
from app.schemas.curriculum import CurriculumWeekOut
from app.services.curriculum import CurriculumService

router = APIRouter(prefix="/api", tags=["curriculum"])


@router.get("/curriculum", response_model=list[CurriculumWeekOut])
def list_curriculum(service: CurriculumService = Depends(get_curriculum_service)):
    return service.list_weeks()
