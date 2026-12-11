import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class EnrollmentIn(BaseModel):
    """POST /api/enrollments 요청 본문. 입력 형식 검증만 담당합니다 (업무 규칙은 서비스 계층)."""

    cohort_id: int
    name: str = Field(min_length=2, max_length=30)
    phone: str = Field(min_length=10, max_length=20)
    age_group: Literal["40대", "50대", "기타"]
    persona: Literal["manager", "business_owner", "other"]
    consent: bool

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if not re.fullmatch(r"01[016789]\d{7,8}", digits):
            raise ValueError("휴대폰 번호 형식이 올바르지 않습니다.")
        return digits

    @field_validator("consent")
    @classmethod
    def must_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("개인정보 수집에 동의해야 신청할 수 있습니다.")
        return value


class EnrollmentCreatedOut(BaseModel):
    """POST /api/enrollments 성공 응답(201)."""

    message: str
    enrollment_id: int
