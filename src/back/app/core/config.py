"""실행 설정을 한 곳에서만 계산합니다. 경로를 다른 파일에서 직접 따지지 않습니다.

환경변수로 덮어쓸 수 있습니다.
- MYAIEDU_DATABASE_URL: DB 주소 (테스트에서 임시 DB를 쓸 때 사용)
- MYAIEDU_FRONT_DIR:    정적 프론트 폴더 (프론트 분리 전에는 static 폴더를 가리킬 수 있음)
"""

import os
from pathlib import Path

# 이 파일: <루트>/src/back/app/core/config.py  ->  parents[4] 가 프로젝트 루트
PROJECT_ROOT = Path(__file__).resolve().parents[4]

DEFAULT_DB_PATH = PROJECT_ROOT / "myaiedu.db"
DATABASE_URL: str = os.environ.get(
    "MYAIEDU_DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
)

FRONT_DIR: Path = Path(
    os.environ.get("MYAIEDU_FRONT_DIR", PROJECT_ROOT / "src" / "front")
)

# 브라우저에 내보낼 명세 문서 목록. 이름은 URL의 키이고, 이 목록에 없는 파일은 읽지 않습니다.
# 임의 경로를 받으면 저장소 안의 다른 파일이 노출될 수 있어서 화이트리스트로만 엽니다.
DOC_SOURCES: dict[str, tuple[str, Path]] = {
    "api": ("API 명세서", PROJECT_ROOT / "docs" / "api" / "API.md"),
    "skill": ("make_api_doc 스킬 가이드", PROJECT_ROOT / ".claude" / "skills" / "make_api_doc" / "SKILL.md"),
}
