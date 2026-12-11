---
name: make_api_doc
description: src/back 백엔드의 라우터·스키마·서비스·예외를 분석해 API 명세 마크다운(docs/api/API.md)을 만든다. "/make_api_doc", "API 문서 만들어줘", "API 명세 갱신" 요청에 사용한다.
---

# /make_api_doc — 백엔드 API 명세 생성

myAIEdu 백엔드(`src/back/app/`)의 HTTP 엔드포인트를 읽어서 `docs/api/API.md`를 만듭니다.
이 스킬은 **문서만** 만듭니다. 소스 코드(`src/back/`, `src/front/`, 레거시 `app/`, `static/`)는 읽기만 하고 수정하지 않습니다.

## 0. 지켜야 할 규칙

- 작업 전에 `.claude/rules/architecture.md`(2장 계층 규칙, 5장 금지 사항)와 `src/back/ARCHITECTURE.md`(5장 응답 계약)를 읽습니다.
- 분석 대상은 `src/back/app/`만입니다. 레거시 `app/`, `static/`은 근거로 쓰지 않습니다.
- 응답 계약은 `{"detail": "메시지"}` 형식이고 프론트 `extractErrorMessage`가 읽습니다. 문서에 이 형식을 그대로 적습니다.
- 코드에서 확인할 수 없는 내용은 추측해서 쓰지 않습니다. 확인되지 않은 항목은 `확인 필요`로 적고 최종 보고에 남깁니다.
- 문서 예시 값은 가짜 값만 씁니다. 실제 수강생 이름, 휴대폰 번호, `myaiedu.db`의 데이터를 넣지 않습니다.
- 명령을 실행하거나 파일을 쓰기 전에는 무엇을 왜 하는지 한국어 한 문장으로 먼저 말합니다.

## 1. 입력 파일 목록

| 역할 | 경로 |
|---|---|
| 진입점, 라우터 등록 | `src/back/app/main.py` |
| 라우터 (분석 대상) | `src/back/app/routers/*.py` (`pages.py`는 HTML 화면이므로 API 명세에서 제외) |
| 요청·응답 모델 | `src/back/app/schemas/*.py` |
| 서비스 조립 | `src/back/app/dependencies.py` |
| 업무 규칙 | `src/back/app/services/*.py` |
| 업무 예외(상태 코드·메시지) | `src/back/app/core/exceptions.py` |
| 출력 양식 | `.claude/skills/make_api_doc/template.md` |

## 2. 분석 절차

### 단계 1. 라우터 등록 확인
`src/back/app/main.py`의 `app.include_router(...)` 줄을 모두 찾습니다. 등록된 라우터 모듈 목록이 분석 범위입니다. 등록되지 않은 라우터 파일은 문서에 넣지 않고 보고에 "미등록 라우터"로 적습니다.

### 단계 2. 엔드포인트 추출
각 라우터 파일에서 다음을 찾습니다. (Grep 패턴 예: `@router\.(get|post|put|patch|delete)\(`)

- `APIRouter(prefix=...)`의 prefix와 데코레이터의 경로를 합쳐 **최종 경로**를 만듭니다. 예: `prefix="/api"` + `"/enrollments"` → `/api/enrollments`.
- HTTP 메서드
- `status_code=` (없으면 200)
- `response_model=` (없으면 반환값을 직접 읽습니다)
- 태그(`tags=`)와 함수명 (`list_xxx`, `create_xxx`)

### 단계 3. 요청 본문 파악
라우터 함수 인자 중 Pydantic 클래스 타입(예: `data: EnrollmentIn`)이 요청 본문입니다. 쿼리·경로 파라미터(`int`, `str`)도 함께 적습니다. 타입이 가리키는 `schemas/` 파일을 열어 다음을 옮깁니다.

- 필드 이름, 타입, 기본값(없으면 필수)
- `Field(min_length=..., max_length=...)`, `Literal[...]` 같은 제약
- `@field_validator`의 검증 규칙과 메시지 (예: 휴대폰 번호 자동 정리, 동의 필수)

### 단계 4. 응답 본문 파악
- `response_model` 클래스의 필드를 옮깁니다.
- 라우터가 직접 만든 응답(예: `EnrollmentCreatedOut(...)`)은 생성 인자를 기준으로 적습니다.
- 응답 필드 중 값이 날짜나 `None`일 수 있는 항목은 그 사실을 적습니다. (예: `start_date`는 `YYYY-MM-DD` 또는 `null`)

### 단계 5. 서비스 추적
라우터의 `Depends(get_xxx_service)` 이름을 `dependencies.py`에서 찾아 서비스 클래스를 확인합니다. 그 다음 라우터가 호출하는 서비스 메서드(예: `service.enroll`)의 본문을 엽니다.

### 단계 6. 실패 응답 추출
서비스 메서드 본문과 그 안에서 호출하는 메서드에서 `raise XxxError(...)`를 모두 찾습니다. 각 예외는 `core/exceptions.py`에서 다음을 확인합니다.

- `status_code` (클래스에 값이 없으면 기본값 `DomainError.status_code`)
- `message` (`__init__`에 적힌 문구)

FastAPI 자체 검증 실패(요청 형식 오류)는 모든 POST 엔드포인트에서 **422**이며, `detail`이 배열 형식입니다. 이 사실을 공통 절에 적습니다.

### 단계 7. 설명 작성
라우터 함수와 서비스 메서드의 docstring·주석에서 "왜 이렇게 동작하는지"를 찾아 엔드포인트 설명에 씁니다. 업무 순서(예: 기수 상태 → 정원 → 중복 확인)가 있으면 순서대로 적습니다.

## 3. 문서 작성

1. `template.md`를 읽습니다.
2. 엔드포인트마다 `{{...}}` 자리표시자를 채웁니다. 엔드포인트 순서는 `main.py`의 `include_router` 순서를 따릅니다.
3. 결과를 `docs/api/API.md`에 씁니다.
   - **원본 파일을 덮어씁니다.** 기존 `docs/api/API.md`가 있으면 그 내용은 사라집니다. 이 문서는 생성물이므로 직접 고친 내용은 다음 실행 때 지워집니다. 직접 고칠 내용은 `template.md`나 소스 코드의 docstring에 씁니다.
   - `docs/api/` 폴더가 없으면 만듭니다.

## 4. 검증 (필수)

문서를 쓴 뒤 아래를 모두 확인합니다. 하나라도 실패하면 최종 보고에 실패 출력을 그대로 적습니다.

1. **자리표시자 잔존 확인:** `docs/api/API.md`에 `{{`나 `}}`가 남아 있으면 안 됩니다.
2. **OpenAPI 교차 검증:** 실제 앱이 만든 명세와 문서의 경로·메서드·성공 상태 코드를 비교합니다. 실행 전에 DB 주소를 임시 파일로 돌려 `myaiedu.db`를 건드리지 않게 합니다. 임시 경로는 세션 scratchpad 폴더를 씁니다.

   ```powershell
   $env:MYAIEDU_DATABASE_URL = "sqlite:///<scratchpad>/openapi_check.db"
   python -c "import sys, json; sys.path.insert(0, 'src/back'); from app.main import app; print(json.dumps(app.openapi(), ensure_ascii=False))"
   ```

   - 출력의 `paths`에 있는 경로·메서드 목록과 문서의 엔드포인트 표를 대조합니다. OpenAPI에는 HTML 화면인 `GET /`(`pages.py`)도 나오므로, 대조할 때 이 항목은 명시적으로 제외합니다.
   - 문서에 있는데 OpenAPI에 없거나, OpenAPI에 있는데 문서에 없는 항목이 있으면 보고합니다.
3. **상태 코드 확인:** 문서의 성공 상태 코드가 OpenAPI 응답 키(`"201"`, `"200"`)와 같은지 확인합니다.
4. **개인정보 확인:** 문서에 실제 이름·휴대폰 번호가 들어가지 않았는지 확인합니다.

## 5. 최종 보고 형식

한국어로 짧게 보고합니다.

- 생성한 파일 경로 (절대 경로 한 줄)
- 엔드포인트 개수와 목록 (메서드 + 경로)
- 검증 1~4의 결과를 각각 `통과` 또는 `실패(출력 첨부)`로 표시
- `확인 필요` 항목과 이유
- "기존 `docs/api/API.md`를 덮어썼다"는 사실 (덮어쓴 경우에만)
