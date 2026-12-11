from pydantic import BaseModel


class DocumentOut(BaseModel):
    """GET /api/docs/{name} 응답. content는 마크다운 원문이고, 줄바꿈과 표 문법을 브라우저에서 해석합니다."""

    name: str
    title: str
    content: str
