from fastapi import APIRouter, Depends

from app.dependencies import get_document_service
from app.schemas.document import DocumentOut
from app.services.document import DocumentService

router = APIRouter(prefix="/api", tags=["documents"])


@router.get("/docs/{name}", response_model=DocumentOut)
def read_document(name: str, service: DocumentService = Depends(get_document_service)):
    # 허용되지 않은 이름은 서비스에서 404로 처리됩니다. 여기서는 응답 모양만 만듭니다.
    title, content = service.read(name)
    return DocumentOut(name=name, title=title, content=content)
