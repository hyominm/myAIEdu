from app.core.config import DOC_SOURCES
from app.core.exceptions import DocumentNotFoundError


class DocumentService:
    """명세 문서 읽기 유스케이스. DB를 쓰지 않고, core/config의 허용 목록에 있는 파일만 읽습니다."""

    def read(self, name: str) -> tuple[str, str]:
        """(제목, 본문)을 돌려줍니다. 허용되지 않은 이름과 없는 파일은 같은 예외로 처리합니다."""
        source = DOC_SOURCES.get(name)
        if source is None:
            raise DocumentNotFoundError()
        title, path = source
        try:
            # 한글 문서이므로 인코딩을 명시합니다. 시스템 기본값에 기대면 Windows에서 깨질 수 있습니다.
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise DocumentNotFoundError()
        return title, content
