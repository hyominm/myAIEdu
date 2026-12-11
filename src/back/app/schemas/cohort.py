from datetime import date

from pydantic import BaseModel


class CohortOut(BaseModel):
    """GET /api/cohorts 응답 한 항목. remaining은 정원에서 현재 신청 인원을 뺀 값입니다."""

    id: int
    name: str
    start_date: date | None  # 응답에서는 YYYY-MM-DD 문자열로 직렬화됩니다.
    price: int | None
    capacity: int
    remaining: int
