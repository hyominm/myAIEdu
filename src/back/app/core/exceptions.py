"""업무 규칙 위반을 나타내는 예외.

서비스 계층은 HTTP를 모릅니다. 상태 코드는 이 클래스의 status_code 속성으로만 정하고,
실제 응답 변환은 app/main.py의 예외 핸들러가 합니다.
"""


class DomainError(Exception):
    """사용자에게 그대로 보여줄 수 있는 업무 규칙 위반."""

    status_code: int = 409

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CohortNotOpenError(DomainError):
    def __init__(self) -> None:
        super().__init__("모집 중인 기수가 아닙니다.")


class CohortFullError(DomainError):
    def __init__(self) -> None:
        super().__init__("정원이 마감되었습니다.")


class AlreadyEnrolledError(DomainError):
    def __init__(self) -> None:
        super().__init__("이미 이 기수에 신청하셨습니다.")


class DocumentNotFoundError(DomainError):
    """허용 목록에 없는 문서 이름이거나 파일이 없을 때. 존재 여부를 자세히 알리지 않도록 한 문구로 통일합니다."""

    status_code = 404

    def __init__(self) -> None:
        super().__init__("문서를 찾을 수 없습니다.")
