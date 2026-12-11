from app.models import CurriculumWeek
from app.repositories.curriculum import CurriculumRepository


class CurriculumService:
    def __init__(self, curriculum: CurriculumRepository) -> None:
        self.curriculum = curriculum

    def list_weeks(self) -> list[CurriculumWeek]:
        return self.curriculum.list_ordered()
