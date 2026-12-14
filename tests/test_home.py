"""HOME — 홈 화면과 공통 화면 틀 (F-HOME-001 ~ 015). 기대값은 docs/FEATURE_CHECKLIST.md 5-A의 표다."""
import datetime as dt

from django.core.management import call_command
from django.utils import timezone

from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.features import feature
from .helpers.site import visibility


class HomeSeedTests(SeedCase):
    """FX-SEED(읽기 전용)로 실제 초기 데이터의 홈 화면 값을 고정한다."""

    # 기능: 홈 히어로 · F-HOME-001 · T-HOME-001-FUNC-001
    @feature("F-HOME-001")
    def test_hero_of_seed_home(self):
        # Given 초기 데이터 / When 홈을 연다 / Then 제목 · 소개문 · CTA 링크
        hero = h.hero(h.soup(self.get("/")))
        self.assertEqual(hero["h1"], "Welcome to the Wagtail Bakery!")
        self.assertEqual(hero["lead"], "A sample site designed to demonstrate the capabilities "
                                       "of the Wagtail Content Management System.")
        self.assertEqual(hero["links"], [("Learn more about Wagtail", "/about/")])

    # 기능: 홈 프로모 · F-HOME-002 · T-HOME-002-FUNC-001
    @feature("F-HOME-002")
    def test_promo_of_seed_home(self):
        promo = h.text(h.soup(self.get("/")).select_one(".promo"))
        self.assertIn("Our most excellent bread", promo)
        self.assertIn("There's a lot that we can say about our bread", promo)

    # 기능: 추천 섹션 1·2·3 · F-HOME-003 · F-HOME-004 · F-HOME-005 · T-HOME-003-FUNC-001
    @feature("F-HOME-003", "F-HOME-004", "F-HOME-005")
    def test_featured_sections_of_seed_home(self):
        s = h.soup(self.get("/"))
        self.assertEqual(h.featured(s, 1), ("Breads", ["Anadama", "Anpan", "Appam", "Arepa"]))
        self.assertEqual(h.featured(s, 2), ("Locations", ["Hof", "Reykjavik", "Vik"]))
        self.assertEqual(h.featured(s, 3), ("Blog", [
            "Tracking Wild Yeast", "Bread and Circuses", "The Great Icelandic Baking Show",
            "The Joy of (Baking) Soda", "The Greatest Thing Since Sliced Bread", "Desserts with Benefits"]))
        # 섹션 2의 소개문은 15단어 + 「…」 (공백 기준 16덩이)
        self.assertEqual([h.words(h.text(li.find("p"))) for li in s.select(".feature-2 li")], [16, 16, 16])

    # 기능: 본문 블록 렌더 (인용 · 이미지 · 제목) · F-HOME-006 · T-HOME-006-FUNC-001
    @feature("F-HOME-006")
    def test_blocks_of_seed_pages(self):
        quote = h.soup(self.get("/blog/sliced-bread/")).select_one("blockquote")
        self.assertEqual(h.text(quote.select_one("p.text")),
                         "Vegetables are a must on a diet. I suggest carrot cake, zucchini bread, and pumpkin pie.")
        self.assertEqual(h.text(quote.select_one("footer p.attribute_name")), "Jim Davis")
        figure = h.soup(self.get("/blog/sliced-bread/")).select_one(".block-image_block figure")
        self.assertEqual(h.text(figure.figcaption), "Belgian Waffle - Creative Commons")
        self.assertIsNotNone(figure.img)
        heading = h.soup(self.get("/locations/new-york/")).select(".location-body h3")
        self.assertEqual(h.texts(heading), ["Never say no to more"])

    # 기능: 상단 메뉴 · F-HOME-007 · T-HOME-007-FUNC-001
    @feature("F-HOME-007")
    def test_menu_of_seed_site(self):
        self.assertEqual(h.menu_items(h.soup(self.get("/"))), [
            ("Breads", "/breads/", False, []), ("Locations", "/locations/", False, []),
            ("Blog", "/blog/", False, []), ("Gallery", "/gallery/", False, []),
            ("Contact Us", "/contact-us/", False, []), ("About", "/about/", False, [])])

    # 기능: 빵 부스러기 · F-HOME-008 · T-HOME-008-FUNC-001
    @feature("F-HOME-008")
    def test_breadcrumb_of_seed_pages(self):
        cases = [
            Case("home", "B-", {"url": "/"}, {"crumb": []}, "코드의 depth<=2 분기 직전"),
            Case("about", "B", {"url": "/about/"}, {"crumb": ["Home", "About"]}, "첫 표시 깊이"),
            Case("tag-page", "M", {"url": "/blog/tags/yeast/"}, {"crumb": []}, "컨텍스트에 페이지가 없다", ""),
        ]
        run_cases(self, cases, lambda c: self.assertEqual(
            h.breadcrumb(h.soup(self.get(c.given["url"]))), c.expect["crumb"]))

    # 기능: 푸터 문구 · F-HOME-009 · T-HOME-009-FUNC-001
    @feature("F-HOME-009")
    def test_footer_of_seed_site(self):
        footer = h.text(h.soup(self.get("/")).select_one("footer"))
        self.assertTrue(footer.startswith("Copyright The Wagtail Bakery , 2019. All rights reserved."))

    # 기능: 일반 페이지 · F-HOME-010 · T-HOME-010-FUNC-001
    @feature("F-HOME-010")
    def test_standard_page_of_seed_site(self):
        s = h.soup(self.get("/about/"))
        self.assertEqual(h.text(s.select_one(".base-header h1")), "About")
        self.assertEqual(len(s.select(".base-header img")), 1)
        self.assertEqual(h.text(s.select_one("main h2")), "Welcome to the Wagtail Demo Site!")

    # 기능: 화면 제목 · 설명 메타 · F-HOME-012 · T-HOME-012-FUNC-001
    @feature("F-HOME-012")
    def test_title_and_description_of_seed_pages(self):
        cases = [
            Case("home-seo-title", "N", {"url": "/"}, {"title": "Wagtail demo bakery Home"}, "SEO 제목이 페이지 제목보다 먼저"),
            Case("blog-seo-title", "N", {"url": "/blog/"}, {"title": "Wagtail demo bakery Wagtail Bakeries Blog"}, "같은 규칙"),
            Case("about-page-title", "N", {"url": "/about/"}, {"title": "Wagtail demo bakery About"}, "SEO 제목이 없으면 페이지 제목"),
        ]

        def body(c):
            s = h.soup(self.get(c.given["url"]))
            self.assertEqual(h.title_tag(s), c.expect["title"])
            self.assertEqual(h.meta_description(s), "")  # 검색 설명이 없으면 빈 값
        run_cases(self, cases, body)

    # 기능: 슬래시 없는 주소 이동 · F-HOME-015 · T-HOME-015-FUNC-001
    @feature("F-HOME-015")
    def test_trailing_slash_redirects(self):
        cases = [
            Case("breads", "N", {"url": "/breads"}, {"to": "/breads/"}, "대표"),
            Case("search-with-query", "N", {"url": "/search?q=bread"}, {"to": "/search/?q=bread"}, "헤더 검색 폼의 실제 경로"),
            Case("tag-link", "N", {"url": "/blog/tags/yeast"}, {"to": "/blog/tags/yeast/"}, "태그 링크"),
            Case("unknown", "E", {"url": "/nope"}, {"to": "/nope/"}, "없는 경로도 먼저 이동"),
        ]

        def body(c):
            r = self.get(c.given["url"])
            self.assertEqual((r.status_code, r["Location"]), (301, c.expect["to"]))
        run_cases(self, cases, body)


class HomeTreeTests(TreeCase):
    """FX-TREE + Factory로 홈 화면의 입력 변형(누락 · 경계 · 상태)을 만든다."""

    # 기능: 홈 히어로 · F-HOME-001 · T-HOME-001-FUNC-002
    @feature("F-HOME-001")
    def test_hero_variants(self):
        cases = [
            Case("with-cta-link", "N", {"link": "about"}, {"links": [("Call to action", "/about/")]}, "대상 있는 CTA"),
            Case("no-cta-link", "M", {"link": None}, {"links": []}, "대상이 없으면 링크 없이 글자만"),
        ]

        def body(c):
            link = self.tree.about if c.given["link"] == "about" else None
            fa.configure_home(self.tree.home, hero_cta_link=link)
            hero = h.hero(h.soup(self.get("/")))
            self.assertEqual(hero["links"], c.expect["links"])
            self.assertIn("Call to action", hero["text"])
            self.assertEqual(hero["h1"], "Welcome")
        run_cases(self, cases, body)

    # 기능: 홈 프로모 · F-HOME-002 · T-HOME-002-FUNC-002
    @feature("F-HOME-002")
    def test_promo_variants(self):
        cases = [
            Case("all-three", "N", {"title": "Promo title", "text": "<p>Promo body</p>", "image": True},
                 {"contains": ["Promo title", "Promo body"]}, "세 칸 모두 있음"),
            Case("none", "M", {"title": "", "text": None, "image": False}, {"text": ""}, "조건문의 세 갈래가 모두 거짓"),
        ]

        def body(c):
            fa.configure_home(
                self.tree.home, promo_title=c.given["title"], promo_text=c.given["text"],
                promo_image=fa.make_image() if c.given["image"] else None)
            promo = h.text(h.soup(self.get("/")).select_one(".promo"))
            for part in c.expect.get("contains", []):
                self.assertIn(part, promo)
            if "text" in c.expect:
                self.assertEqual(promo, c.expect["text"])
        run_cases(self, cases, body)

    # 기능: 추천 섹션 1 (최대 4) · F-HOME-003 · T-HOME-003-FUNC-002
    @feature("F-HOME-003")
    def test_featured_section_1_limit(self):
        cases = [
            Case("0-children", "M", {"n": 0}, {"titles": []}, "경계 0"),
            Case("3-children", "B-", {"n": 3}, {"count": 3}, "한도 −1"),
            Case("4-children", "B", {"n": 4}, {"count": 4}, "한도"),
            Case("5-children", "B+", {"n": 5}, {"count": 4}, "한도 +1: 5번째는 안 보인다"),
            Case("5-one-unpublished", "S", {"n": 5, "unpublish": 1}, {"count": 4, "skips": 1}, "게시 취소한 자식은 빠진다"),
        ]

        def body(c):
            fa.configure_home(self.tree.home, featured_section_1_title="Breads",
                              featured_section_1=self.tree.breads)
            breads = [fa.make_bread(self.tree.breads, f"Loaf {i}") for i in range(c.given["n"])]
            if c.given.get("unpublish"):
                fa.unpublish(breads[c.given["unpublish"]])
            titles = h.featured(h.soup(self.get("/")), 1)[1]
            shown = [b.title for b in breads if not (c.given.get("unpublish") and b is breads[c.given["unpublish"]])]
            self.assertEqual(titles, c.expect.get("titles", shown[:4]))
            self.assertEqual(len(titles), c.expect.get("count", len(titles)))
        run_cases(self, cases, body)

    # 기능: 추천 섹션 1 (연결 안 됨) · F-HOME-003 · T-HOME-003-FUNC-003
    @feature("F-HOME-003")
    def test_featured_section_1_not_linked(self):
        self.assertEqual(h.featured(h.soup(self.get("/")), 1), (None, []))   # 섹션이 비어 있다

    # 기능: 추천 섹션 2 (최대 3, 소개문 15단어) · F-HOME-004 · T-HOME-004-FUNC-001
    @feature("F-HOME-004")
    def test_featured_section_2_limit_and_intro(self):
        cases = [
            Case("2-children", "B-", {"n": 2, "words": 14}, {"count": 2, "words": 14}, "개수 한도 −1 · 14단어는 그대로"),
            Case("3-children", "B", {"n": 3, "words": 15}, {"count": 3, "words": 15}, "한도 · 15단어는 그대로"),
            Case("4-children", "B+", {"n": 4, "words": 16}, {"count": 3, "words": 16}, "한도 +1 · 16단어는 15단어 + 「…」"),
        ]

        def body(c):
            fa.configure_home(self.tree.home, featured_section_2_title="Places",
                              featured_section_2=self.tree.locations)
            intro = " ".join(f"w{i}" for i in range(c.given["words"]))
            places = [fa.make_location(self.tree.locations, f"Place {i}", introduction=intro, week=[])
                      for i in range(c.given["n"])]
            s = h.soup(self.get("/"))
            self.assertEqual(len(s.select(".feature-2 li")), c.expect["count"])
            self.assertEqual({h.words(h.text(li.find("p"))) for li in s.select(".feature-2 li")}, {c.expect["words"]})
        run_cases(self, cases, body)

    # 기능: 추천 섹션 3 (최대 6) · F-HOME-005 · T-HOME-005-FUNC-001
    @feature("F-HOME-005")
    def test_featured_section_3_limit(self):
        cases = [
            Case("5-posts", "B-", {"n": 5}, {"count": 5}, "한도 −1"),
            Case("6-posts", "B", {"n": 6}, {"count": 6}, "한도"),
            Case("7-posts", "B+", {"n": 7}, {"count": 6}, "한도 +1: 7번째는 안 보인다"),
            Case("6-all-unpublished", "S", {"n": 6, "unpublish_all": True}, {"count": 0}, "빈 상태"),
        ]

        def body(c):
            fa.configure_home(self.tree.home, featured_section_3_title="Blog", featured_section_3=self.tree.blog)
            posts = [fa.make_blog(self.tree.blog, f"Story {i}") for i in range(c.given["n"])]
            if c.given.get("unpublish_all"):
                for p in posts:
                    fa.unpublish(p)
            self.assertEqual(len(h.soup(self.get("/")).select(".feature-3 li")), c.expect["count"])
        run_cases(self, cases, body)

    # 기능: 본문 블록 렌더 · F-HOME-006 · T-HOME-006-FUNC-002
    @feature("F-HOME-006")
    def test_block_variants(self):
        img = fa.make_image("Block image")
        cases = [
            Case("heading-h2", "N", {"blocks": [fa.heading("Big", "h2")]}, {"sel": "main h2", "text": ["Big"]}, "크기 h2"),
            Case("heading-h4", "N", {"blocks": [fa.heading("Small", "h4")]}, {"sel": "main h4", "text": ["Small"]}, "크기 h4"),
            Case("paragraph", "N", {"blocks": [fa.paragraph("<p>Plain words.</p>")]},
                 {"sel": ".block-paragraph_block p", "text": ["Plain words."]}, "문단"),
            Case("quote", "N", {"blocks": [fa.quote("To be.", "Someone")]},
                 {"sel": "blockquote p.text", "text": ["To be."]}, "인용문"),
            Case("quote-who", "N", {"blocks": [fa.quote("To be.", "Someone")]},
                 {"sel": "blockquote footer p.attribute_name", "text": ["Someone"]}, "인용한 사람"),
            Case("image-caption", "N", {"blocks": [fa.image_block(img, "Cap", "Source")]},
                 {"sel": ".block-image_block figcaption", "text": ["Cap - Source"]}, "이미지 + 캡션 + 출처"),
            Case("image-caption-only", "M", {"blocks": [fa.image_block(img, "Cap")]},
                 {"sel": ".block-image_block figcaption", "text": ["Cap -"]}, "출처가 없어도 구분 표시(-)가 남는다"),
            Case("empty-body", "M", {"blocks": []}, {"sel": "[class^=block-]", "text": []}, "본문이 비어 있다"),
        ]

        def body(c):
            page = fa.make_standard(self.tree.home, body=fa.stream(*c.given["blocks"]))
            s = h.soup(self.get(page.url))
            self.assertEqual(h.texts(s.select(c.expect["sel"])), c.expect["text"])
        run_cases(self, cases, body)

    # 기능: 상단 메뉴 · F-HOME-007 · T-HOME-007-FUNC-002
    @feature("F-HOME-007")
    def test_menu_variants(self):
        names = ["Breads", "Locations", "Blog", "Gallery", "Contact Us", "About"]

        def labels():
            return [m[0] for m in h.menu_items(h.soup(self.get("/")))]

        cases = [
            Case("default", "N", {}, {"labels": names}, "뼈대의 6개"),
            Case("hide-breads", "S", {"hide": "breads"}, {"labels": names[1:]}, "메뉴 표시를 끈 항목은 빠진다"),
            Case("unpublish-gallery", "S", {"unpublish": "gallery"}, {"labels": [n for n in names if n != "Gallery"]},
                 "게시 취소한 항목은 빠진다"),
            Case("none-in-menu", "M", {"hide_all": True}, {"labels": []}, "경계 0"),
        ]

        def body(c):
            tree = self.tree
            if "hide" in c.given:
                fa.set_menu(getattr(tree, c.given["hide"]), False)
            if "unpublish" in c.given:
                fa.unpublish(getattr(tree, c.given["unpublish"]))
            if c.given.get("hide_all"):
                for name in ("breads", "locations", "blog", "gallery", "form", "about"):
                    fa.set_menu(getattr(tree, name), False)
            self.assertEqual(labels(), c.expect["labels"])
        run_cases(self, cases, body)

    # 기능: 하위 메뉴(드롭다운) · F-HOME-007 · T-HOME-007-FUNC-003
    @feature("F-HOME-007")
    def test_submenu_shows_dropdown(self):
        fa.make_bread(self.tree.breads, "Menu bread", show_in_menus=True)
        items = h.menu_items(h.soup(self.get("/")))
        self.assertEqual(items[0], ("Breads", "/breads/", True, ["Menu bread"]))

    # 기능: 빵 부스러기 · F-HOME-008 · T-HOME-008-FUNC-002
    @feature("F-HOME-008")
    def test_breadcrumb_depth_four(self):
        bread = fa.make_bread(self.tree.breads, "Crumb bread")
        self.assertEqual(h.breadcrumb(h.soup(self.get(bread.url))), ["Home", "Breads", "Crumb bread"])

    # 기능: 푸터 문구 · F-HOME-009 · T-HOME-009-FUNC-002
    @feature("F-HOME-009")
    def test_footer_variants(self):
        cases = [
            Case("none", "M", {"bodies": []}, {"has": ""}, "푸터 문구 0건"),
            Case("one", "N", {"bodies": ["<p>First footer</p>"]}, {"has": "First footer"}, "1건"),
            Case("two", "N", {"bodies": ["<p>First footer</p>", "<p>Second footer</p>"]}, {"has": "First footer"},
                 "여러 건이면 첫 건만"),
        ]

        def body(c):
            from bakerydemo.base.models import FooterText
            FooterText.objects.all().delete()
            for b in c.given["bodies"]:
                fa.make_footer(b)
            footer = h.text(h.soup(self.get("/")).select_one("footer"))
            self.assertEqual(footer.replace("Second footer", "").strip(), c.expect["has"])
        run_cases(self, cases, body)

    # 기능: 일반 페이지 · F-HOME-010 · T-HOME-010-FUNC-002
    @feature("F-HOME-010")
    def test_standard_page_without_image_or_body(self):
        s = h.soup(self.get("/about/"))
        self.assertEqual(h.text(s.select_one("h1")), "About")
        self.assertEqual(len(s.select(".base-header img")), 0)

    # 기능: 404 화면 · F-HOME-011 · T-HOME-011-FUNC-001
    @feature("F-HOME-011")
    def test_not_found_pages(self):
        cases = [
            Case("top", "E", {"url": "/nope/"}, {}, "대표 비정상값"),
            Case("under-breads", "E", {"url": "/breads/nope/"}, {}, "하위 경로"),
            Case("under-locations", "E", {"url": "/locations/zzz/"}, {}, "하위 경로"),
            Case("documents", "E", {"url": "/documents/1/x.pdf"}, {}, "문서가 없을 때"),
        ]

        def body(c):
            r = self.get(c.given["url"])
            self.assertEqual(r.status_code, 404)
        run_cases(self, cases, body)

    # 기능: 404 화면 모양 · F-HOME-011 · T-HOME-011-FUNC-002
    @feature("F-HOME-011")
    def test_not_found_page_content(self):
        s = h.soup(self.get("/nope/"))
        self.assertEqual(h.text(s.select_one("main")), "Page not found Sorry, this page could not be found.")
        self.assertEqual(h.title_tag(s), "Wagtail demo bakery")
        self.assertEqual(len(h.menu_items(s)), 6)   # 404 화면에도 메뉴가 나온다

    # 기능: 화면 제목 · 설명 메타 · F-HOME-012 · T-HOME-012-FUNC-002
    @feature("F-HOME-012")
    def test_title_and_description_variants(self):
        cases = [
            Case("page-title", "N", {"seo": "", "desc": ""}, {"title": "Wagtail demo bakery About", "desc": ""}, "SEO 제목 없음"),
            Case("seo-title", "N", {"seo": "Custom SEO", "desc": ""}, {"title": "Wagtail demo bakery Custom SEO", "desc": ""}, "SEO 제목 우선"),
            Case("description", "N", {"seo": "", "desc": "About us."}, {"title": "Wagtail demo bakery About", "desc": "About us."},
                 "검색 설명이 메타 태그로"),
        ]

        def body(c):
            fa.update_page(self.tree.about, seo_title=c.given["seo"], search_description=c.given["desc"])
            s = h.soup(self.get("/about/"))
            self.assertEqual(h.title_tag(s), c.expect["title"])
            self.assertEqual(h.meta_description(s), c.expect["desc"])
        run_cases(self, cases, body)

    # 기능: 공개 상태 반영 · F-HOME-013 · T-HOME-013-FUNC-001
    @feature("F-HOME-013")
    def test_visibility_follows_page_state(self):
        """게시 취소 · 예약 · 만료가 목록 · 태그 · 홈 · 검색 · API · 사이트맵에 함께 반영된다 (C-01)."""
        fa.configure_home(self.tree.home, featured_section_3_title="Blog", featured_section_3=self.tree.blog)
        keep = fa.make_blog(self.tree.blog, "Other story", tags=["bread"])
        post = fa.make_blog(self.tree.blog, "Zebrafish story", tags=["bread"])
        fa.reindex()
        base = visibility(self, post=post, tag="bread", word="Zebrafish")
        self.assertEqual(base, {"blog_list": 2, "detail_status": 200, "tag_list": 2, "home_section3": 2, "search": 1,
                                "api_total": 9, "api_detail_status": 200, "sitemap": 9})
        gone = {"blog_list": 1, "detail_status": 404, "tag_list": 1, "home_section3": 1, "search": 0,
                "api_total": 8, "api_detail_status": 404, "sitemap": 8}

        def snap(c):
            return visibility(self, post=post, tag="bread", word="Zebrafish")

        def body(c):
            action = c.given["action"]
            if action == "unpublish":
                fa.unpublish(post)
            elif action == "scheduled":
                fa.unpublish(post)
                fa.schedule_go_live(post, timezone.now() + dt.timedelta(days=1))
            elif action == "expired-before-command":
                fa.set_expiry(post, timezone.now() - dt.timedelta(days=1))
            elif action == "expired-after-command":
                fa.set_expiry(post, timezone.now() - dt.timedelta(days=1))
                call_command("publish_scheduled_pages", verbosity=0)
            fa.reindex()
            self.assertEqual(snap(c), c.expect["snap"])
        cases = [
            Case("unpublished", "S", {"action": "unpublish"}, {"snap": gone}, "모든 노출 위치에서 빠진다"),
            Case("scheduled-for-tomorrow", "S", {"action": "scheduled"}, {"snap": gone}, "예약 전에는 비공개"),
            Case("expired-before-command", "B-", {"action": "expired-before-command"}, {"snap": base},
                 "만료 시각이 지나도 정리 명령 전에는 아직 공개 (S-17)"),
            Case("expired-after-command", "B+", {"action": "expired-after-command"}, {"snap": gone},
                 "정리 명령(publish_scheduled_pages) 뒤에는 비공개"),
        ]
        run_cases(self, cases, body)

    # 기능: 비밀번호 보호 페이지 · F-HOME-014 · T-HOME-014-FUNC-001
    @feature("F-HOME-014")
    def test_password_protected_page(self):
        fa.restrict_with_password(self.tree.about)
        r = self.get("/about/")
        self.assertEqual(r.status_code, 200)                                  # 내용이 아니라 비밀번호 화면
        self.assertIsNotNone(h.soup(r).select_one("input[type=password]"))
        self.assertNotIn("/about/", self.get("/sitemap.xml").content.decode())
        self.assertEqual(self.get("/api/v2/pages/", {"slug": "about"}).json()["meta"]["total_count"], 0)
        self.assertIn("About", [m[0] for m in h.menu_items(h.soup(self.get("/")))])   # 메뉴에는 그대로 나온다
