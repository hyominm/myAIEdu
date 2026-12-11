"""API 계약 테스트. 임시 DB를 써서 실제 myaiedu.db는 건드리지 않습니다.

실행 (pytest가 있을 때):  pytest tests/test_api.py
pytest 없이 실행:          python tests/test_api.py
"""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 설정은 import 시점에 읽히므로, app을 import하기 전에 환경변수를 정합니다.
_TMP_DB = Path(tempfile.mkdtemp()) / "test.db"
os.environ["MYAIEDU_DATABASE_URL"] = f"sqlite:///{_TMP_DB.as_posix()}"
os.environ["MYAIEDU_FRONT_DIR"] = str(ROOT / "static")  # 프론트 분리 전까지는 static을 사용

sys.path.insert(0, str(ROOT / "src" / "back"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

CAPACITY = 15  # app/db/seed.py의 DEFAULT_COHORT 정원


def valid_payload(cohort_id: int, phone: str = "010-1234-5678", **overrides) -> dict:
    payload = {
        "cohort_id": cohort_id,
        "name": "홍길동",
        "phone": phone,
        "age_group": "40대",
        "persona": "manager",
        "consent": True,
    }
    payload.update(overrides)
    return payload


def test_curriculum_returns_eight_weeks_in_order(client):
    res = client.get("/api/curriculum")
    assert res.status_code == 200
    weeks = res.json()
    assert [w["week_no"] for w in weeks] == list(range(1, 9))
    assert set(weeks[0].keys()) == {"week_no", "topic", "description", "deliverable"}


def test_cohorts_lists_open_cohort_with_remaining(client):
    res = client.get("/api/cohorts")
    assert res.status_code == 200
    cohorts = res.json()
    assert len(cohorts) >= 1
    first = cohorts[0]
    assert set(first.keys()) == {"id", "name", "start_date", "price", "capacity", "remaining"}
    assert first["remaining"] <= first["capacity"]


def test_enrollment_success_returns_201_and_message(client):
    cohort_id = client.get("/api/cohorts").json()[0]["id"]
    res = client.post("/api/enrollments", json=valid_payload(cohort_id, phone="01011110001"))
    assert res.status_code == 201
    body = res.json()
    assert body["message"] == "신청이 완료되었습니다."
    assert isinstance(body["enrollment_id"], int)


def test_duplicate_enrollment_returns_409_with_detail(client):
    cohort_id = client.get("/api/cohorts").json()[0]["id"]
    payload = valid_payload(cohort_id, phone="01022220002")
    assert client.post("/api/enrollments", json=payload).status_code == 201
    res = client.post("/api/enrollments", json=payload)
    assert res.status_code == 409
    assert res.json() == {"detail": "이미 이 기수에 신청하셨습니다."}


def test_invalid_phone_returns_422_with_value_error_prefix(client):
    cohort_id = client.get("/api/cohorts").json()[0]["id"]
    res = client.post("/api/enrollments", json=valid_payload(cohort_id, phone="12345678901"))
    assert res.status_code == 422
    msg = res.json()["detail"][0]["msg"]
    assert msg == "Value error, 휴대폰 번호 형식이 올바르지 않습니다."


def test_no_consent_returns_422(client):
    cohort_id = client.get("/api/cohorts").json()[0]["id"]
    res = client.post("/api/enrollments", json=valid_payload(cohort_id, consent=False))
    assert res.status_code == 422


def test_unknown_cohort_returns_409(client):
    res = client.post("/api/enrollments", json=valid_payload(999999, phone="01033330003"))
    assert res.status_code == 409
    assert res.json() == {"detail": "모집 중인 기수가 아닙니다."}


def test_capacity_full_returns_409(client):
    # 새 임시 DB에서 정원을 채우고 다음 신청이 막히는지 확인합니다.
    cohort_id = client.get("/api/cohorts").json()[0]["id"]
    existing = client.get("/api/cohorts").json()[0]["remaining"]
    for i in range(existing):
        phone = f"010{4000000 + i:08d}"
        assert client.post("/api/enrollments", json=valid_payload(cohort_id, phone=phone)).status_code == 201
    assert client.get("/api/cohorts").json()[0]["remaining"] == 0
    res = client.post("/api/enrollments", json=valid_payload(cohort_id, phone="01099999999"))
    assert res.status_code == 409
    assert res.json() == {"detail": "정원이 마감되었습니다."}


def test_docs_api_returns_api_spec_markdown(client):
    res = client.get("/api/docs/api")
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) == {"name", "title", "content"}
    assert body["name"] == "api"
    assert "# myAIEdu API 명세" in body["content"]


def test_docs_skill_returns_skill_guide(client):
    res = client.get("/api/docs/skill")
    assert res.status_code == 200
    assert "make_api_doc" in res.json()["content"]


def test_unknown_document_returns_404_without_reading_files(client):
    # 허용 목록에 없는 이름은 파일 경로로 해석하지 않고 같은 404 문구를 돌려줍니다.
    res = client.get("/api/docs/unknown")
    assert res.status_code == 404
    assert res.json() == {"detail": "문서를 찾을 수 없습니다."}


def test_index_serves_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]


if __name__ == "__main__":
    # pytest 없이 직접 실행하는 간이 러너
    tests = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    passed = failed = 0
    with TestClient(app) as client:
        for test in tests:
            try:
                test(client)
                passed += 1
                print(f"PASS {test.__name__}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {test.__name__}: {exc!r}")
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
