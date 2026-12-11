from pydantic import BaseModel, ConfigDict


class CurriculumWeekOut(BaseModel):
    """GET /api/curriculum 응답 한 항목."""

    model_config = ConfigDict(from_attributes=True)

    week_no: int
    topic: str
    description: str
    deliverable: str
