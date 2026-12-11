"""초기 데이터(커리큘럼, 1기). 빈 테이블일 때만 넣습니다."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Cohort, CurriculumWeek

# 기획서의 8주 커리큘럼 (주차, 주제, 설명, 산출물)
CURRICULUM = [
    (1, "AI 기초", "AI가 무엇인지, 업무에서 어디에 쓰이는지 이해합니다.", "업무 중 AI가 도울 수 있는 일 목록"),
    (2, "프롬프트 작성", "역할·목적·조건을 담은 질문 쓰는 법을 익힙니다.", "업무별 프롬프트 모음"),
    (3, "안전한 사용법", "개인정보·회사 자료 보호와 결과 검증 습관을 배웁니다.", "업무 AI 사용 수칙"),
    (4, "문서 작성", "보고서, 회의록, 공지문 초안을 작성하고 다듬습니다.", "실제 업무 문서 템플릿"),
    (5, "홍보물 제작", "포스터 문구, SNS 글, 소개 문구를 만듭니다.", "홍보물 문구 세트"),
    (6, "고객 응대 자동화", "자주 받는 문의의 답변 초안과 응대 매뉴얼을 만듭니다.", "고객 응대 문구 모음"),
    (7, "도구 선택", "목적별 도구를 비교하고 무료/유료 판단 기준을 세웁니다.", "나에게 맞는 도구 조합"),
    (8, "루틴 완성 및 발표", "주간 업무 루틴을 설계하고 결과를 발표합니다.", "나만의 업무 루틴 카드 + 발표"),
]

# 정원·수강료·개강일은 기획서에서 아직 확정되지 않은 임시값입니다.
DEFAULT_COHORT = {"name": "1기", "capacity": 15, "price": None, "start_date": None, "status": "open"}


def seed(db: Session) -> None:
    """빈 DB일 때만 커리큘럼과 1기를 넣습니다. 여러 번 실행해도 중복되지 않습니다."""
    if db.scalar(select(func.count()).select_from(CurriculumWeek)) == 0:
        for week_no, topic, description, deliverable in CURRICULUM:
            db.add(
                CurriculumWeek(
                    week_no=week_no,
                    topic=topic,
                    description=description,
                    deliverable=deliverable,
                )
            )

    if db.scalar(select(func.count()).select_from(Cohort)) == 0:
        db.add(Cohort(**DEFAULT_COHORT))

    db.commit()
