"""Fixture (FX-*): 테스트 환경 준비 · 정리 (docs/TEST_STANDARD.md 3절).

테스트 클래스는 아래 셋 중 하나를 **상속**해서 쓴다(`unittest.TestCase`나 `django.test.TestCase`를 바로 상속하지 않는다).

- `TreeCase` : FX-TREE. 빈 뼈대 사이트를 만들고 Factory로 필요한 데이터만 더한다. 상태를 바꾸는 테스트용.
- `SeedCase` : FX-SEED. 실제 초기 데이터 전체(`load_initial_data`). **읽기 전용**으로만 쓴다.
- `EmptyCase`: FX-ENV만. 마이그레이션 직후 빈 DB가 필요할 때(초기 데이터 적재 자체를 시험할 때).

독립성: 클래스마다 트랜잭션 안에서 데이터를 만들고 클래스가 끝나면 되돌린다. 테스트마다 클래스 데이터의 복사본을 받는다.
재현성: 임시 미디어 폴더 · 메일함 · 캐시를 클래스마다 비운다. 시각은 필요한 테스트에서 FX-CLOCK(`frozen_now`)으로 고정한다.
"""
import contextlib
import io
import logging

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings

from . import env, factories


class BaseCase(TestCase):
    """FX-ENV + FX-CLIENT: 임시 미디어 폴더, 로그인하지 않은 방문자 클라이언트(`self.client`), 캐시 비우기."""

    @classmethod
    def setUpClass(cls):
        media = override_settings(MEDIA_ROOT=env.MEDIA_DIR)
        media.enable()
        cls.addClassCleanup(media.disable)
        cache.clear()
        # 없는 주소(404) 요청이 시험 출력에 경고로 쏟아지지 않게 한다(요청 로그만 낮춘다)
        request_logger = logging.getLogger("django.request")
        old_level = request_logger.level
        request_logger.setLevel(logging.CRITICAL)
        cls.addClassCleanup(request_logger.setLevel, old_level)
        super().setUpClass()
        cls.addClassCleanup(cache.clear)

    def setUp(self):
        super().setUp()
        cache.clear()      # 사이트 루트 경로 캐시가 이전 테스트의 것으로 남지 않게
        mail.outbox = []   # FX-MAIL: 보낸 메일함을 비운 상태로 시작

    def get(self, url, data=None, **kwargs):
        return self.client.get(url, data, **kwargs)


class EmptyCase(BaseCase):
    """마이그레이션 직후의 DB 그대로(기본 사이트 · 기본 페이지가 있다)."""


class TreeCase(BaseCase):
    """FX-TREE. `self.tree`에 홈 · breads · locations · blog · gallery · form · about 페이지가 있다."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.tree = factories.build_tree()


class SeedCase(BaseCase):
    """FX-SEED. 실제 초기 데이터. 읽기 전용."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        with contextlib.redirect_stdout(io.StringIO()):
            call_command("load_initial_data")
