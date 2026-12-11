from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Student


class StudentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_phone(self, phone: str) -> Student | None:
        return self.db.scalar(select(Student).where(Student.phone == phone))

    def add(self, student: Student) -> Student:
        """세션에 넣고 flush해서 id를 확보합니다. 커밋은 서비스가 합니다."""
        self.db.add(student)
        self.db.flush()
        return student
