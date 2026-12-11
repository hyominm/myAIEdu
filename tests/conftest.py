import pytest
from fastapi.testclient import TestClient

import test_api  # 임시 DB 환경변수를 정하고 app을 로드합니다.


@pytest.fixture
def client():
    # with 블록이 lifespan(테이블 생성 + 시드)을 실행합니다.
    with TestClient(test_api.app) as c:
        yield c
