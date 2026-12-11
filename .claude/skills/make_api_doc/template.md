<!--
  make_api_doc 출력 양식.
  이 파일은 SKILL.md가 읽는 원본 양식이며, 실행 결과는 docs/api/API.md에 쓰입니다.
  {{...}} 자리표시자를 모두 채우고, 채울 값이 없으면 "확인 필요"로 씁니다.
  반복 블록은 <!-- ENDPOINT:BEGIN --> ~ <!-- ENDPOINT:END --> 사이를 엔드포인트 수만큼 복제합니다.
  이 주석은 최종 문서에 남기지 않습니다.
-->

# myAIEdu API 명세

> 이 문서는 `/make_api_doc`이 `src/back/app/` 소스를 읽어 자동 생성합니다. **직접 수정하지 마세요.** 다음 실행 때 덮어씌워집니다.
> 생성일: {{generated_date}} · 분석 범위: `src/back/app/` (`pages.py` 제외)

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
{{endpoint_summary_rows}}

## 3. 공통 오류

| 상태 코드 | 발생 조건 | 응답 본문 예시 |
|---|---|---|
| 409 | 업무 규칙 위반 (예: 정원 마감). 서비스가 던진 `DomainError` 하위 예외를 `main.py` 핸들러가 변환합니다. | `{"detail": "정원이 마감되었습니다."}` |
| 422 | 요청 형식 검증 실패 (FastAPI·Pydantic 자동 검증). 모든 요청 본문에 해당합니다. | `{"detail": [{"loc": ["body", "필드명"], "msg": "...", "type": "..."}]}` |

## 4. 엔드포인트 상세

<!-- ENDPOINT:BEGIN -->
### {{N}}. {{METHOD}} {{PATH}}

{{description}}

- **태그:** {{tag}}
- **라우터 함수:** `{{router_function}}` (`{{router_file}}`)
- **서비스:** `{{service_class}}.{{service_method}}` (`{{service_file}}`)

#### 요청

- **경로·쿼리 파라미터:** {{path_query_params}}
- **본문:** {{request_schema_name}} (`{{schema_file}}`)

| 필드 | 타입 | 필수 | 제약 | 설명 |
|---|---|---|---|---|
{{request_field_rows}}

#### 성공 응답

- **상태 코드:** {{success_status}}
- **본문 모델:** {{response_schema_name}}

| 필드 | 타입 | 설명 |
|---|---|---|
{{response_field_rows}}

응답 예시:

```json
{{response_example}}
```

#### 실패 응답

| 상태 코드 | 예외 클래스 | `detail` 메시지 | 발생 조건 |
|---|---|---|---|
{{error_rows}}

#### 요청 예시

```json
{{request_example}}
```
<!-- ENDPOINT:END -->

## 5. 변경 이력

- {{generated_date}}: 자동 생성.
