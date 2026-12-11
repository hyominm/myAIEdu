from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.config import FRONT_DIR

router = APIRouter(tags=["pages"])


@router.get("/")
def index() -> FileResponse:
    return FileResponse(FRONT_DIR / "index.html")
