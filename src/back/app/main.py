"""FastAPI 앱 조립. 라우터 등록, 예외 변환, 정적 파일, 시작 시 초기화만 담당합니다.

실행: uvicorn app.main:app --app-dir src/back --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  테이블을 Base.metadata에 등록합니다.
from app.core.config import FRONT_DIR
from app.core.exceptions import DomainError
from app.db.seed import seed
from app.db.session import Base, SessionLocal, engine
from app.routers import cohorts, curriculum, documents, enrollments, pages


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    # 기존 응답 형식({"detail": "..."})과 같게 유지합니다. 프론트 extractErrorMessage가 이 형식을 읽습니다.
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


def create_app() -> FastAPI:
    app = FastAPI(title="myAIEdu", lifespan=lifespan)

    app.add_exception_handler(DomainError, domain_error_handler)

    app.include_router(pages.router)
    app.include_router(curriculum.router)
    app.include_router(cohorts.router)
    app.include_router(enrollments.router)
    app.include_router(documents.router)

    app.mount("/static", StaticFiles(directory=FRONT_DIR), name="static")
    return app


app = create_app()
