"""DATA — 초기 데이터 적재 (F-DATA-001 ~ 004). 기대값은 docs/FEATURE_CHECKLIST.md의 DATA 표다."""
import contextlib
import io
import os
import tempfile

from django.core.management import call_command
from django.test import override_settings

from bakerydemo.base.models import FooterText, FormField, FormPage, GalleryPage, HomePage, People, StandardPage
from bakerydemo.blog.models import BlogPage, BlogPageTag, BlogPeopleRelationship
from bakerydemo.breads.models import BreadIngredient, BreadPage, BreadType, Country
from bakerydemo.locations.models import LocationOperatingHours, LocationPage

from .fixtures import EmptyCase
from .helpers.cases import Case, run_cases
from .helpers.compat import Image, Page, Site
from .helpers.features import feature


class DataLoadTests(EmptyCase):

    def load(self):
        with contextlib.redirect_stdout(io.StringIO()):
            call_command("load_initial_data")

    def assert_counts(self, cases):
        run_cases(self, cases, lambda c: self.assertEqual(c.given["model"].objects.count(), c.expect["n"]))

    # 기능: 초기 데이터 페이지 수 · F-DATA-001 · T-DATA-001-FUNC-001
    @feature("F-DATA-001")
    def test_page_counts_after_load(self):
        self.assertEqual(Page.objects.count(), 2)          # 적재 전: 루트 + 기본 환영 페이지
        self.load()
        self.assert_counts([
            Case("all-pages", "N", {"model": Page}, {"n": 31}, "루트 포함 전체"),
            Case("breads", "N", {"model": BreadPage}, {"n": 11}, "빵"),
            Case("blog", "N", {"model": BlogPage}, {"n": 6}, "블로그 글"),
            Case("locations", "N", {"model": LocationPage}, {"n": 6}, "지점"),
            Case("form", "N", {"model": FormPage}, {"n": 1}, "문의 폼"),
            Case("gallery", "N", {"model": GalleryPage}, {"n": 1}, "갤러리"),
            Case("home", "N", {"model": HomePage}, {"n": 1}, "홈"),
            Case("standard", "N", {"model": StandardPage}, {"n": 1}, "일반 페이지"),
        ])

    # 기능: 초기 데이터 적재의 반복 · F-DATA-001 · T-DATA-001-FUNC-002
    @feature("F-DATA-001")
    def test_loading_twice_keeps_the_same_counts(self):
        self.load()
        self.load()
        self.assertEqual((Page.objects.count(), Image.objects.count()), (31, 37))

    # 기능: 초기 데이터 이미지 · F-DATA-002 · T-DATA-002-FUNC-001
    @feature("F-DATA-002")
    def test_images_are_loaded_and_files_copied(self):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            self.load()
            files = sum(len(f) for _, _, f in os.walk(media))
            self.assertEqual((Image.objects.count(), os.listdir(media), files), (37, ["original_images"], 39))

    # 기능: 기본 사이트 교체 · F-DATA-003 · T-DATA-003-FUNC-001
    @feature("F-DATA-003")
    def test_default_site_is_replaced(self):
        self.assertEqual([(s.hostname, s.port, s.root_page.title) for s in Site.objects.all()],
                         [("localhost", 80, "Welcome to your new Wagtail site!")])
        self.load()
        self.assertEqual([(s.hostname, s.port, s.is_default_site, s.root_page.title) for s in Site.objects.all()],
                         [("127.0.0.1", 8000, True, "Welcome to the Wagtail Bakery!")])
        self.assertFalse(Page.objects.filter(title="Welcome to your new Wagtail site!").exists())

    # 기능: 연관 데이터 · F-DATA-004 · T-DATA-004-FUNC-001
    @feature("F-DATA-004")
    def test_related_rows_after_load(self):
        self.load()
        self.assert_counts([
            Case("countries", "N", {"model": Country}, {"n": 25}, "원산지"),
            Case("bread-types", "N", {"model": BreadType}, {"n": 18}, "빵 종류"),
            Case("ingredients", "N", {"model": BreadIngredient}, {"n": 5}, "재료"),
            Case("people", "N", {"model": People}, {"n": 4}, "저자"),
            Case("blog-tags", "N", {"model": BlogPageTag}, {"n": 12}, "글-태그 연결"),
            Case("blog-authors", "N", {"model": BlogPeopleRelationship}, {"n": 8}, "글-저자 연결"),
            Case("hours", "N", {"model": LocationOperatingHours}, {"n": 42}, "영업시간 줄(지점 6 x 7)"),
            Case("form-fields", "N", {"model": FormField}, {"n": 5}, "폼 입력 항목"),
            Case("footer", "N", {"model": FooterText}, {"n": 1}, "푸터 문구"),
        ])
