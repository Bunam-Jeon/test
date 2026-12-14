"""Parameterized Testing 공통 구조 (docs/TEST_STANDARD.md 5절).

한 기능의 케이스는 `Case` 표로 적고, 같은 실행 · 검증 흐름을 `run_cases`로 돌린다.
행을 늘리는 것이 테스트를 늘리는 방법이다. 테스트 본문을 복사하지 않는다.
"""
from dataclasses import dataclass, field

from django.core import mail
from django.core.cache import cache
from django.db import transaction

KINDS = ("N", "B-", "B", "B+", "E", "M", "S")  # 정상 · 경계 직전 · 경계 · 경계 직후 · 비정상 · 누락 · 상태


@dataclass(frozen=True)
class Case:
    name: str                 # 행 이름. 같은 표 안에서 고유. 예: "seed", "13-page2"
    kind: str                 # KINDS 중 하나 (FEATURE_CHECKLIST 4절)
    given: dict = field(default_factory=dict)   # 입력(데이터)
    expect: dict = field(default_factory=dict)  # 기대 결과
    why: str = ""             # 선정 근거 (체크리스트 「선정 근거」)
    suspect: str = ""         # 기존 버그로 의심되는 동작이면 S-번호 (지금 값을 그대로 고정한다)

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"kind는 {KINDS} 중 하나여야 한다: {self.kind!r}")


def run_cases(testcase, cases, body):
    """모든 케이스에 같은 `body(case)`를 돌린다. 하나가 실패해도 나머지는 계속 돌고 실패한 행 이름이 보인다.

    케이스마다 DB 저장점 안에서 돌리고 끝나면 되돌린다(행끼리 데이터가 섞이지 않는다). 캐시와 메일함도 비운다.
    """
    names = [c.name for c in cases]
    assert len(names) == len(set(names)), f"케이스 이름이 겹친다: {names}"
    for case in cases:
        label = f"{case.kind}:{case.name}" + (f" [의심 {case.suspect}]" if case.suspect else "")
        with testcase.subTest(label):
            cache.clear()
            mail.outbox = []
            with transaction.atomic():
                body(case)
                transaction.set_rollback(True)
