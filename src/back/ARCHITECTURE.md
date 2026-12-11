# myAIEdu 백엔드 아키텍처

## 1. 계층 구조

```
            HTTP 요청
                │
┌───────────────▼────────────────┐
│ routers/   (진입점)             │  요청 → 서비스 호출 → 응답 모양 변환
│ schemas/   (HTTP 입출력 모델)    │  Pydantic 검증, 응답 직렬화
└───────────────┬────────────────┘
                │ 호출
┌───────────────▼────────────────┐
│ services/  (업무 규칙·유스케이스) │  신청 순서 규칙, 트랜잭션 커밋
│                                │  HTTP·Pydantic 모름
└───────────────┬────────────────┘
                │ 호출
┌───────────────▼────────────────┐
│ repositories/ (데이터 접근)      │  SQLAlchemy 쿼리만, 커밋 안 함
└───────────────┬────────────────┘
                │
┌───────────────▼────────────────┐
│ models/    (ORM 테이블)          │
└───────────────┬────────────────┘
                │
              SQLite

공통(어느 계층에서든 import 가능, 아래 계층에 의존하지 않음)
  core/   config(경로·DB 주소), exceptions(업무 예외)
  db/     session(엔진·Base·get_db), seed(초기 데이터)
조립
  dependencies.py  리포지토리·서비스를 만들어 라우터에 주입
  main.py          앱 생성, 라우터 등록, 예외 핸들러, 정적 파일
```

### 의존 방향 규칙

| 계층 | 가져올 수 있는 것 | 가져오면 안 되는 것 |
|---|---|---|
| routers | schemas, services, dependencies, core | models 직접 조작, db 세션 직접 사용 |
| services | repositories, models, core | schemas(HTTP 모델), fastapi, HTTPException |
| repositories | models, sqlalchemy | services, routers, 커밋 |
| models | db.session(Base) | 그 밖의 모든 계층 |
| schemas | pydantic | models, services, db |
| core | 표준 라이브러리 | 그 밖의 모든 계층 |

이 규칙을 지키면 "웹 프레임워크를 바꾸거나 DB를 바꿔도 업무 규칙(services)은 그대로" 유지됩니다.

## 2. 디렉터리

```
src/back/
├─ ARCHITECTURE.md
└─ app/
   ├─ main.py            앱 조립 (create_app)
   ├─ dependencies.py    의존성 조립 (Composition Root)
   ├─ core/
   │  ├─ config.py       경로, DATABASE_URL, FRONT_DIR (환경변수로 덮어쓰기 가능)
   │  └─ exceptions.py   DomainError 및 하위 예외 (status_code 보유)
   ├─ db/
   │  ├─ session.py      engine, SessionLocal, Base, get_db
   │  └─ seed.py         커리큘럼·1기 초기 데이터
   ├─ models/            ORM 테이블 (curriculum, cohort, student, enrollment)
   ├─ schemas/           요청·응답 모델 (curriculum, cohort, enrollment)
   ├─ repositories/      DB 조회·추가 (curriculum, cohort, student, enrollment)
   ├─ services/          유스케이스 (curriculum, cohort, enrollment)
   └─ routers/           HTTP 엔드포인트 (pages, curriculum, cohorts, enrollments)
tests/test_api.py         API 계약 테스트 (임시 DB 사용)
```

파일 이름은 계층 폴더 안에서 같은 도메인끼리 맞춥니다. 예를 들어 `enrollment`는 models, schemas, repositories, services, routers에 모두 있습니다. 한 기능을 고치려면 같은 이름의 파일들만 보면 됩니다.

## 3. 요청 흐름 (신청 예시)

```
POST /api/enrollments
 1. routers/enrollments.py   EnrollmentIn 검증(422)  → EnrollmentCommand로 변환
 2. services/enrollment.py   enroll(command)
      a. 기수 상태 확인        → 아니면 CohortNotOpenError
      b. 정원 확인             → 가득 차면 CohortFullError
      c. 수강생 찾기/만들기    (students repo)
      d. 중복 신청 확인        → 있으면 AlreadyEnrolledError
      e. 신청 추가 + commit    (enrollments repo, 트랜잭션은 서비스가 소유)
 3. 예외는 main.py의 domain_error_handler가 {"detail": 메시지}, 409로 변환
 4. 성공 시 routers가 {"message", "enrollment_id"}, 201 반환
```

## 4. 핵심 설계 결정

1. **서비스는 HTTP 모델을 받지 않습니다.** 기존에는 `services.enroll`이 `schemas.EnrollmentIn`을 받아 웹 계층에 묶여 있었습니다. 지금은 `EnrollmentCommand`(dataclass)를 받아, 서비스를 HTTP 없이 단위 테스트할 수 있습니다.
2. **예외로 상태 코드를 정하지 않습니다.** 서비스는 `CohortFullError` 같은 도메인 예외만 던지고, 상태 코드는 예외 클래스의 `status_code`에 적어 둡니다. 새 규칙이 생기면 예외 클래스 하나만 추가하면 됩니다.
3. **리포지토리는 커밋하지 않습니다.** 트랜잭션 경계(commit)는 서비스 한 곳에서 관리해, 여러 리포지토리를 한 트랜잭션으로 묶을 수 있습니다.
4. **의존성은 `dependencies.py`에서만 조립합니다.** 라우터가 세션이나 리포지토리를 직접 만들지 않으므로, 테스트에서 `app.dependency_overrides`로 가짜 서비스를 끼울 수 있습니다.
5. **경로는 `core/config.py` 한 곳에서만 계산합니다.** 파일 위치가 바뀌어도 `parents[n]` 계산이 흩어져 있지 않습니다. DB 위치는 `MYAIEDU_DATABASE_URL`로 바꿀 수 있습니다.
6. **API 계약은 그대로 유지합니다.** 응답 키, 상태 코드, 한국어 메시지, 422 형식이 기존과 같아서 `static/js/app.js`를 고치지 않아도 됩니다.

## 5. 응답 계약 (프론트와의 약속)

| 엔드포인트 | 성공 | 실패 |
|---|---|---|
| `GET /api/curriculum` | 200 `[{week_no, topic, description, deliverable}]` | - |
| `GET /api/cohorts` | 200 `[{id, name, start_date, price, capacity, remaining}]` (모집 중만) | - |
| `POST /api/enrollments` | 201 `{message, enrollment_id}` | 409 `{detail}`, 422 Pydantic 기본 형식 |
| `GET /api/docs/{name}` | 200 `{name, title, content}` (`api`, `skill`만) | 404 `{detail}` |

## 6. 검증 결과

- `tests/test_api.py` 9개 테스트 통과 (임시 DB 사용).
- 기존 `app/`과 새 `src/back/app/`에 같은 조회·검증 요청을 보내 응답 JSON을 비교했고, 결과는 동일했습니다.

## 7. 알려진 한계 (이번 리팩토링에서 동작을 바꾸지 않았습니다)

- **정원 동시성:** 정원 확인과 저장이 같은 원자적 작업이 아닙니다. 동시에 마지막 자리에 신청하면 정원을 넘을 수 있습니다. 해결 방향은 서비스에서 INSERT 후 개수를 다시 세고 초과 시 롤백하거나, DB 제약·잠금을 쓰는 것입니다. 운영 전에 처리해야 합니다.
- **전화번호 동시 가입:** 같은 번호로 동시에 처음 신청하면 UNIQUE 위반이 발생하고 500이 될 수 있습니다. `IntegrityError`를 잡아 재조회하는 방식이 필요합니다.
- **개인정보:** 이름·전화번호를 평문으로 저장합니다 (CLAUDE.md 참고).
- **동의 검사 위치:** `consent`는 스키마(입력 검증)에서만 확인합니다. 업무 규칙으로 옮기려면 `EnrollmentCommand`에 포함시키면 됩니다.

## 8. 새 기능을 추가하는 순서

1. `models/`에 테이블 추가 (스키마 변경 시 기존 DB 재생성 필요, CLAUDE.md 참고)
2. `repositories/`에 조회·추가 함수 작성 (커밋 금지)
3. `services/`에 유스케이스 작성, 규칙 위반은 `core/exceptions.py`에 예외 추가
4. `schemas/`에 요청·응답 모델 작성
5. `routers/`에 엔드포인트 작성, `main.py`에 `include_router` 추가
6. `dependencies.py`에 의존성 함수 추가
7. `tests/test_api.py`에 계약 테스트 추가

## 9. 실행

```powershell
# 새 구조로 실행 (기존 root app/ 과 별개로 동작)
uvicorn app.main:app --app-dir src/back --port 8001 --reload

# 프론트가 아직 static/ 에 있을 때
$env:MYAIEDU_FRONT_DIR = "static"
uvicorn app.main:app --app-dir src/back --port 8001

# 테스트
python tests/test_api.py        # pytest 없이
pytest tests/test_api.py        # pytest 설치 후
```
