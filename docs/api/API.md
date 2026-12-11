# myAIEdu API 명세

> 이 문서는 `/make_api_doc`이 `src/back/app/` 소스를 읽어 자동 생성합니다. **직접 수정하지 마세요.** 다음 실행 때 덮어씌워집니다.
> 생성일: 2026-12-09 · 분석 범위: `src/back/app/` (`pages.py` 제외)

## 1. 개요

| 항목 | 내용 |
|---|---|
| 기본 주소 | `http://127.0.0.1:8001` (`uvicorn app.main:app --app-dir src/back --port 8001`) |
| 요청·응답 형식 | JSON (`Content-Type: application/json`) |
| 인코딩 | UTF-8 |
| 인증 | 없음 (MVP 범위) |
| 응답 계약 | 업무 오류는 `{"detail": "메시지"}`로 응답하고, 프론트 `extractErrorMessage`가 이 형식을 읽습니다. |

## 2. 엔드포인트 요약

| 메서드 | 경로 | 설명 | 성공 | 주요 실패 |
|---|---|---|---|---|
| GET | `/api/curriculum` | 8주 커리큘럼 목록 조회 | 200 | 없음 |
| GET | `/api/cohorts` | 모집 중인 기수와 남은 정원 조회 | 200 | 없음 |
| POST | `/api/enrollments` | 기수 수강 신청 | 201 | 409 (기수 마감·정원 마감·중복 신청), 422 (입력 형식 오류) |
| GET | `/api/docs/{name}` | 명세 문서 원문 조회 (`api`, `skill`만 허용) | 200 | 404 (허용되지 않은 이름) |

## 3. 공통 오류

| 상태 코드 | 발생 조건 | 응답 본문 예시 |
|---|---|---|
| 409 | 업무 규칙 위반 (예: 정원 마감). 서비스가 던진 `DomainError` 하위 예외를 `main.py` 핸들러가 변환합니다. | `{"detail": "정원이 마감되었습니다."}` |
| 422 | 요청 형식 검증 실패 (FastAPI·Pydantic 자동 검증). 요청 본문이 있는 엔드포인트에 해당합니다. | `{"detail": [{"loc": ["body", "consent"], "msg": "개인정보 수집에 동의해야 신청할 수 있습니다.", "type": "value_error"}]}` |

## 4. 엔드포인트 상세

### 1. GET /api/curriculum

8주 과정의 주차별 주제, 설명, 산출물을 주차 순서대로 돌려줍니다. 업무 규칙이 없고 저장된 내용을 그대로 응답합니다.

- **태그:** curriculum
- **라우터 함수:** `list_curriculum` (`src/back/app/routers/curriculum.py`)
- **서비스:** `CurriculumService.list_weeks` (`src/back/app/services/curriculum.py`)

#### 요청

- **경로·쿼리 파라미터:** 없음
- **본문:** 없음

#### 성공 응답

- **상태 코드:** 200
- **본문 모델:** `CurriculumWeekOut` 목록 (`src/back/app/schemas/curriculum.py`)

| 필드 | 타입 | 설명 |
|---|---|---|
| week_no | integer | 주차 번호 |
| topic | string | 주차 주제 |
| description | string | 주차 설명 |
| deliverable | string | 주차 산출물 |

응답 예시 (값은 예시입니다):

```json
[
  {
    "week_no": 1,
    "topic": "예시 주차 주제",
    "description": "예시 설명",
    "deliverable": "예시 산출물"
  }
]
```

#### 실패 응답

없음 (이 엔드포인트가 던지는 업무 예외는 없습니다.)

#### 요청 예시

```
GET /api/curriculum
```

---

### 2. GET /api/cohorts

모집 중(`status == "open"`)인 기수만 돌려줍니다. `remaining`은 정원에서 현재 신청 인원을 뺀 값이며, 0 이하로 내려가지 않는다는 보장은 코드에서 확인되지 않아 **확인 필요**입니다.

- **태그:** cohorts
- **라우터 함수:** `list_open_cohorts` (`src/back/app/routers/cohorts.py`)
- **서비스:** `CohortService.list_open_with_remaining` (`src/back/app/services/cohort.py`)

#### 요청

- **경로·쿼리 파라미터:** 없음
- **본문:** 없음

#### 성공 응답

- **상태 코드:** 200
- **본문 모델:** `CohortOut` 목록 (`src/back/app/schemas/cohort.py`)

| 필드 | 타입 | 설명 |
|---|---|---|
| id | integer | 기수 ID (신청 시 `cohort_id`로 사용) |
| name | string | 기수 이름 |
| start_date | string (YYYY-MM-DD) 또는 null | 개강일. 기획상 미확정이면 null |
| price | integer 또는 null | 수강료(원). 기획상 미확정이면 null |
| capacity | integer | 정원 |
| remaining | integer | 남은 자리 수 (정원 − 현재 신청 인원) |

응답 예시 (값은 예시입니다):

```json
[
  {
    "id": 1,
    "name": "예시 기수",
    "start_date": null,
    "price": null,
    "capacity": 15,
    "remaining": 14
  }
]
```

#### 실패 응답

없음 (이 엔드포인트가 던지는 업무 예외는 없습니다.)

#### 요청 예시

```
GET /api/cohorts
```

---

### 3. POST /api/enrollments

수강생을 찾아 신청을 저장합니다. 같은 휴대폰 번호로 다른 기수에 이미 신청한 적이 있으면 기존 수강생 정보를 재사용합니다.

처리 순서 (`EnrollmentService.enroll`):

1. 기수가 존재하고 `open` 상태인지 확인 → 아니면 409
2. 현재 신청 인원이 정원 이상인지 확인 → 그러면 409
3. 휴대폰 번호로 수강생을 찾고, 없으면 새로 만듦
4. 같은 기수에 이미 신청했는지 확인 → 그러면 409
5. 신청을 저장하고 커밋

> **알려진 한계:** 2번(정원 확인)과 5번(저장)이 한 원자적 작업이 아닙니다. 동시에 마지막 자리에 신청하면 정원을 넘을 수 있습니다. 운영 전 처리가 필요합니다. (`src/back/ARCHITECTURE.md` 7장)

- **태그:** enrollments
- **라우터 함수:** `create_enrollment` (`src/back/app/routers/enrollments.py`)
- **서비스:** `EnrollmentService.enroll` (`src/back/app/services/enrollment.py`)

#### 요청

- **경로·쿼리 파라미터:** 없음
- **본문:** `EnrollmentIn` (`src/back/app/schemas/enrollment.py`)

| 필드 | 타입 | 필수 | 제약 | 설명 |
|---|---|---|---|---|
| cohort_id | integer | 예 | 없음 | 신청할 기수 ID (`GET /api/cohorts`의 `id`) |
| name | string | 예 | 2~30자 | 수강생 이름. 로그에 남기지 않습니다. |
| phone | string | 예 | 10~20자, 숫자 정리 후 `01[016789]` 시작 10~11자리 | 휴대폰 번호. 하이픈 등은 자동으로 제거되어 저장됩니다. 형식이 틀리면 422 |
| age_group | string | 예 | `40대`, `50대`, `기타` 중 하나 | 연령대 |
| persona | string | 예 | `manager`, `business_owner`, `other` 중 하나 | 신청자 유형 |
| consent | boolean | 예 | `true`여야 함 | 개인정보 수집 동의. `false`면 422 |

#### 성공 응답

- **상태 코드:** 201
- **본문 모델:** `EnrollmentCreatedOut` (`src/back/app/schemas/enrollment.py`)

| 필드 | 타입 | 설명 |
|---|---|---|
| message | string | 완료 안내 문구 (`신청이 완료되었습니다.`) |
| enrollment_id | integer | 새로 만든 신청 ID |

응답 예시 (값은 예시입니다):

```json
{
  "message": "신청이 완료되었습니다.",
  "enrollment_id": 1
}
```

#### 실패 응답

| 상태 코드 | 예외 클래스 | `detail` 메시지 | 발생 조건 |
|---|---|---|---|
| 409 | `CohortNotOpenError` | 모집 중인 기수가 아닙니다. | `cohort_id`의 기수가 없거나 `status`가 `open`이 아님 |
| 409 | `CohortFullError` | 정원이 마감되었습니다. | 현재 신청 인원이 정원 이상 |
| 409 | `AlreadyEnrolledError` | 이미 이 기수에 신청하셨습니다. | 같은 휴대폰 번호가 이 기수에 이미 신청함 |
| 422 | (FastAPI 검증) | `휴대폰 번호 형식이 올바르지 않습니다.` | `phone` 형식 오류 |
| 422 | (FastAPI 검증) | `개인정보 수집에 동의해야 신청할 수 있습니다.` | `consent`가 `false` |
| 422 | (FastAPI 검증) | Pydantic 기본 형식 | 이름 길이, `age_group`·`persona` 허용값 등 그 밖의 형식 오류 |

#### 요청 예시

값은 가짜 예시입니다.

```json
{
  "cohort_id": 1,
  "name": "홍길동",
  "phone": "010-0000-0000",
  "age_group": "40대",
  "persona": "manager",
  "consent": true
}
```

---

### 4. GET /api/docs/{name}

명세 문서 원문을 마크다운 문자열로 돌려줍니다. 대시보드(`src/front/index.html`)의 문서 탭이 이 API를 씁니다. 허용 목록(`core/config.py`의 `DOC_SOURCES`)에 있는 이름만 읽으며, 목록 밖의 이름은 파일 경로로 해석하지 않습니다.

- **태그:** documents
- **라우터 함수:** `read_document` (`src/back/app/routers/documents.py`)
- **서비스:** `DocumentService.read` (`src/back/app/services/document.py`)

#### 요청

- **경로 파라미터:** `name` (문자열). 허용 값: `api`(API 명세서), `skill`(스킬 가이드)
- **본문:** 없음

#### 성공 응답

- **상태 코드:** 200
- **본문 모델:** `DocumentOut` (`src/back/app/schemas/document.py`)

| 필드 | 타입 | 설명 |
|---|---|---|
| name | string | 요청한 문서 이름 |
| title | string | 문서 제목 (예: `API 명세서`) |
| content | string | 마크다운 원문 (YAML 머리말 포함 가능) |

응답 예시 (값은 예시입니다):

```json
{
  "name": "api",
  "title": "API 명세서",
  "content": "# myAIEdu API 명세\n..."
}
```

#### 실패 응답

| 상태 코드 | 예외 클래스 | `detail` 메시지 | 발생 조건 |
|---|---|---|---|
| 404 | `DocumentNotFoundError` | 문서를 찾을 수 없습니다. | 허용 목록에 없는 이름, 또는 파일이 없음 |

#### 요청 예시

```
GET /api/docs/skill
```

---

## 5. 변경 이력

- 2026-12-09: 자동 생성.
