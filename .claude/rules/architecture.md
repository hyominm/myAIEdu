# myAIEdu 아키텍처 및 코딩 규칙

이 문서는 myAIEdu에서 작성하는 모든 코드가 따라야 하는 구조 규칙입니다.
새 파일을 만들거나 기존 파일을 고칠 때마다 먼저 확인합니다.
자세한 설계 배경은 `src/back/ARCHITECTURE.md`를 봅니다.

## 0. 전환 상태 (먼저 읽기)

- **목표 구조:** `src/back/` (백엔드), `src/front/` (프론트엔드). 새 코드는 반드시 여기에 작성합니다.
- **레거시:** 루트의 `app/`, `static/`, `main.py`는 아직 서비스 중입니다. 전환 전까지 수정은 최소한으로 하고, 새 기능은 `src/back/`에만 추가합니다.
- **실행(새 구조):** `uvicorn app.main:app --app-dir src/back --port 8001`
- **프론트 임시 설정:** 프론트가 `src/front/`로 옮겨지기 전에는 `MYAIEDU_FRONT_DIR=static`을 설정합니다.

## 1. 폴더 구조 (강제)

```
myAIEdu/
├─ main.py                 # 루트 실행 진입점 (레거시, 수정 최소화)
├─ CLAUDE.md
├─ .claude/rules/          # 이 규칙 문서
├─ .claude/skills/         # 프로젝트 스킬 (예: make_api_doc, 백엔드 분석 후 docs/api/API.md 생성)
├─ docs/api/               # 자동 생성 API 명세 (/make_api_doc 출력, 직접 수정 금지)
├─ tests/                  # 테스트만 둡니다
├─ src/
│  ├─ back/                # 백엔드 (FastAPI)
│  │  ├─ ARCHITECTURE.md
│  │  └─ app/
│  │     ├─ main.py        # 앱 조립만
│  │     ├─ dependencies.py
│  │     ├─ core/          # 설정, 업무 예외
│  │     ├─ db/            # 세션, 시드
│  │     ├─ models/        # ORM 테이블
│  │     ├─ schemas/       # 요청·응답 모델 (Pydantic)
│  │     ├─ repositories/  # DB 조회·추가
│  │     ├─ services/      # 업무 규칙, 트랜잭션
│  │     └─ routers/       # HTTP 엔드포인트
│  └─ front/               # 프론트엔드 (정적 파일)
│     ├─ index.html
│     ├─ css/
│     └─ js/
└─ (레거시: app/, static/)
```

- 새 파일은 위 폴더 중 하나에만 둡니다. 루트나 `src/` 바로 아래에 코드 파일을 만들지 않습니다.
- 폴더를 새로 만들면 그 역할을 이 문서에 먼저 추가합니다.

## 2. 백엔드 계층 규칙

### 2.1 의존 방향 (반드시 지킴)

```
routers → services → repositories → models
   ↘ schemas          ↘ core
dependencies.py가 위 계층들을 조립
```

| 계층 | import 할 수 있는 것 | import 하면 안 되는 것 |
|---|---|---|
| `routers/` | schemas, services, dependencies, core | models 직접 사용, db 세션 직접 사용, repositories |
| `services/` | repositories, models, core | schemas, fastapi, HTTPException, Request |
| `repositories/` | models, sqlalchemy | services, routers, schemas |
| `models/` | db.session의 Base | 그 밖의 모든 계층 |
| `schemas/` | pydantic | models, services, db |
| `core/` | 표준 라이브러리 | 그 밖의 모든 계층 |
| `db/` | core, models(seed만) | routers, services |

위반 예시: 라우터에서 `db.query(...)`를 직접 쓰거나, 서비스에서 `HTTPException`을 던지는 코드는 금지입니다.

### 2.2 계층별 책임

- **routers:** 요청 받기, 서비스 호출, 응답 모양 만들기. 업무 판단을 하지 않습니다. 라우터는 얇게 유지하고 함수 본문은 5줄 안팎을 목표로 합니다.
- **services:** 업무 규칙과 순서를 담당합니다. 커밋과 롤백은 서비스만 합니다. 규칙 위반은 `core/exceptions.py`의 `DomainError` 하위 예외로 던집니다.
- **repositories:** SQL 조회와 추가만 합니다. `commit()`은 호출하지 않고 `flush()`까지만 합니다.
- **models:** 테이블 정의만 둡니다. 업무 로직을 넣지 않습니다.
- **schemas:** HTTP 입출력 모양과 입력 형식 검증만 둡니다. 업무 규칙(예: 정원 확인)은 넣지 않습니다.
- **dependencies.py:** 리포지토리와 서비스를 만드는 함수만 둡니다. 라우터 안에서 직접 생성하지 않습니다.

### 2.3 예외와 응답

- 업무 규칙 위반은 `DomainError` 하위 클래스를 만들어 씁니다. 상태 코드는 클래스의 `status_code`에 적습니다. 서비스에서 상태 코드 숫자를 다루지 않습니다.
- 예외 → HTTP 변환은 `main.py`의 예외 핸들러 한 곳에서만 합니다.
- 응답 형식 `{"detail": "메시지"}`는 프론트 `extractErrorMessage`가 읽으므로 바꾸지 않습니다. 형식을 바꾸면 `src/front/js/app.js`도 함께 고칩니다.

### 2.4 명명 규칙

- 같은 도메인은 같은 파일 이름을 씁니다 (예: `enrollment.py`는 models, schemas, repositories, services, routers에 모두 존재).
- 클래스: 리포지토리는 `XxxRepository`, 서비스는 `XxxService`, 예외는 `XxxError`.
- 함수명은 동사로 시작합니다 (`list_`, `get`, `add`, `enroll`).
- 라우터 함수는 `list_xxx`, `create_xxx`처럼 동작이 드러나게 짓습니다.

### 2.5 설정과 경로

- 파일 경로는 `core/config.py`에서만 계산합니다. 다른 파일에서 `Path(__file__).parents[n]`을 쓰지 않습니다.
- DB 주소와 프론트 폴더는 환경변수(`MYAIEDU_DATABASE_URL`, `MYAIEDU_FRONT_DIR`)로 바꿀 수 있어야 합니다.
- 비밀번호나 토큰을 코드에 쓰지 않습니다.

### 2.6 DB와 트랜잭션

- 한 요청의 쓰기 작업은 서비스 한 메서드 안에서 끝냅니다. 여러 번 나눠 커밋하지 않습니다.
- 스키마 변경은 `models/`에 반영하고, 기존 `myaiedu.db`는 재생성이 필요하다고 PR 설명과 CLAUDE.md에 적습니다. 마이그레이션 도구는 아직 없습니다.
- 개인정보(이름, 휴대폰)를 로그에 남기지 않습니다.

## 3. 프론트엔드 규칙 (`src/front/`)

- 프레임워크 없이 HTML, CSS, 바닐라 JS만 씁니다. 빌드 단계를 추가하지 않습니다.
- 동적 텍스트는 `textContent`로 넣습니다. `innerHTML`은 쓰지 않습니다.
- 파일 경로는 `/static/...` 절대 경로를 씁니다. 마운트 경로가 바뀌면 HTML과 JS를 함께 고칩니다.
- 기본 글자 크기 18px 등 4050 대상 디자인 기준을 유지합니다 (`css/style.css`).
- API 호출은 `/api/...` 경로를 쓰고, 응답 형식은 2.3절의 계약을 따릅니다.

## 4. 테스트 규칙

- 테스트는 `tests/`에만 둡니다.
- API 계약 테스트는 임시 DB를 씁니다 (`tempfile`로 만든 경로). 실제 `myaiedu.db`를 테스트에서 쓰지 않습니다.
- 새 엔드포인트나 업무 규칙마다 최소 한 개의 테스트를 추가합니다.
- 실행: `python tests/test_api.py`(pytest 없이) 또는 `pytest tests/` (pytest 설치 후). pytest는 현재 requirements.txt에 없습니다.

## 5. 금지 사항

- `src/back/` 밖에 백엔드 코드를 만들지 않습니다.
- `src/front/` 밖에 프론트 코드를 만들지 않습니다.
- 라우터 파일에 SQL이나 업무 규칙을 넣지 않습니다.
- 서비스 파일에 FastAPI 객체나 HTTP 상태 코드를 넣지 않습니다.
- 한 파일에 여러 계층을 섞지 않습니다.
- 레거시 `app/`을 새 기능의 근거로 복사하지 않습니다. 새 구조를 따릅니다.
- 설계 결정을 바꾸는 경우 이 문서와 `ARCHITECTURE.md`를 같은 변경에서 함께 고칩니다.

## 6. 작업 체크리스트 (코드 작성 후)

1. 새 파일이 2장의 계층 폴더 중 올바른 곳에 있는가?
2. import가 2.1절의 방향 규칙을 어기지 않는가?
3. 업무 규칙이 서비스에, HTTP 처리가 라우터에 있는가?
4. 새 기능에 테스트가 있는가?
5. 프론트 응답 형식과 `textContent` 규칙을 지켰는가?
