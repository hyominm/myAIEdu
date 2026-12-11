# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트 개요

4050 AI 업무 루틴 8주 과정의 수강 신청 웹앱(MVP)입니다. 커리큘럼 조회와 수강 신청만 제공하며, 결제·관리자 화면·알림은 아직 없습니다. 정원(15명), 수강료(없음), 개강일(없음)은 기획상 미확정인 임시값입니다.

## 명령어

가상환경은 프로젝트 안의 `.venv`를 씁니다 (Windows 기준).

```powershell
.\.venv\Scripts\Activate.ps1                 # 가상환경 활성화
pip install -r requirements.txt              # 의존성 설치 (가상환경 생성은: py -m venv .venv)
python main.py                               # 서버 실행 (http://127.0.0.1:8000, reload 켜짐)
uvicorn app.main:app --reload --port 8001    # 포트를 바꿔 실행하고 싶을 때
```

- 빌드 단계는 없습니다.
- 린터와 포매터는 설정되어 있지 않습니다.
- 자동 테스트 스위트는 아직 없습니다. 현재 검증은 `fastapi.testclient.TestClient`로 API를 직접 호출하는 방식이었고, 해당 스크립트는 저장소에 포함되어 있지 않습니다. 테스트를 추가할 때는 `tests/`에 두고 단일 테스트는 `pytest tests/파일명.py::테스트명`으로 실행하도록 합니다 (pytest는 현재 requirements.txt에 없음).

## 아키텍처 (큰 그림)

**요청 흐름:** 브라우저(`static/`) → FastAPI(`app/main.py`) → 검증(`app/schemas.py`) → 규칙(`app/services.py`) → SQLAlchemy 모델(`app/models.py`) → SQLite(`myaiedu.db`)

- **서버 진입점:** `app/main.py`의 `app` 객체가 API와 정적 파일을 함께 제공합니다. `/`는 `static/index.html`을 돌려주고, `/api/*`는 JSON을 돌려줍니다. `main.py`(루트)는 이 앱을 uvicorn으로 띄우는 얇은 실행 파일입니다.
- **시작 시 초기화:** `lifespan`에서 `Base.metadata.create_all`로 테이블을 만들고, `app/seed.py`의 `seed()`가 빈 테이블에만 8주 커리큘럼과 1기를 넣습니다. 스키마 마이그레이션 도구(Alembic)는 없으므로 모델을 바꾸면 기존 `myaiedu.db`를 지우고 다시 만들어야 합니다.
- **신청 규칙은 `services.enroll()`에 모여 있습니다.** 기수 상태 확인 → 정원 확인 → 전화번호로 수강생 찾기(없으면 생성) → 같은 기수 중복 확인 → 신청 저장 순서입니다. 규칙을 어기면 `EnrollmentError`를 던지고, 라우터가 이를 HTTP 409로 바꿉니다.
- **입력 검증은 `schemas.EnrollmentIn`에 있습니다.** 전화번호는 숫자만 남겨 정규화하고, 동의(`consent`)가 `False`면 422가 나옵니다. 검증 실패 메시지는 프론트(`static/js/app.js`의 `extractErrorMessage`)가 읽는 형식에 맞춰져 있으니, 응답 형식을 바꾸면 프론트도 함께 고쳐야 합니다.
- **수강생 식별 기준은 휴대폰 번호**입니다 (`students.phone` UNIQUE). 같은 번호로 다른 기수에 신청하면 기존 수강생 레코드를 재사용합니다.
- **프론트엔드는 프레임워크 없는 정적 파일**입니다. 기본 글자 크기를 18px로 잡은 4050 대상 디자인이며(`static/css/style.css`), 모든 동적 텍스트는 `textContent`로 넣어 `innerHTML`을 쓰지 않습니다.
- **설정값 위치:** 기수 정원·가격·개강일 기본값은 `app/seed.py`의 `DEFAULT_COHORT`, 커리큘럼 내용은 `app/seed.py`의 `CURRICULUM`에 있습니다. DB 경로는 `app/database.py`의 `DB_PATH`입니다.

## 주의할 점

- 개인정보(이름, 휴대폰 번호)를 평문으로 저장합니다. 실제 모집 전에는 암호화나 해시 처리가 필요합니다. 개인정보 동의 문구의 보관 기간(1년)은 화면에 적혀 있을 뿐 자동 삭제 기능은 없습니다.
- 정원 확인과 저장이 같은 트랜잭션에 묶여 있지 않아, 동시에 마지막 자리에 신청하면 정원을 넘을 수 있습니다. 운영 전에 잠금 처리가 필요합니다.
- 기획서의 미확정 값(정원, 수강료, 개강일)을 바꿀 때는 화면 문구와 `app/seed.py`를 함께 확인합니다.
