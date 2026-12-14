"""BLOG — 블로그 목록 · 글 상세 (F-BLOG-001 ~ 006). 기대값은 docs/FEATURE_CHECKLIST.md 5-C의 표다."""
import datetime as dt

from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.features import feature

D = dt.date
SEED_POSTS = [
    ("The Great Icelandic Baking Show", "March 21, 2019 by Lightnin' Hopkins"),
    ("Desserts with Benefits", "Feb. 24, 2019 by Olivia Ava"),
    ("Bread and Circuses", "Feb. 14, 2019 by Olivia Ava"),
    ("The Joy of (Baking) Soda", "Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson"),
    ("The Greatest Thing Since Sliced Bread", "Feb. 2, 2019 by Roberta Johnson, Lightnin' Hopkins"),
    ("Tracking Wild Yeast", "Jan. 12, 2019 by Roberta Johnson"),
]
SEED_TAGS = ["baking", "dessert", "fermentation", "fire", "grain", "sandwich", "soda", "yeast"]


def post_cards(s):
    return [(h.text(li.select_one(".blog-list-title")), h.text(li.select_one(".footer")))
            for li in s.select(".blog-list-item")]


def messages(response):
    return h.texts(h.soup(response).select(".messages li"))


class BlogSeedTests(SeedCase):

    # 기능: 블로그 목록 · F-BLOG-001 · T-BLOG-001-FUNC-001
    @feature("F-BLOG-001")
    def test_list_of_seed_posts(self):
        self.assertEqual(post_cards(h.soup(self.get("/blog/"))), SEED_POSTS)

    # 기능: 태그 목록 · F-BLOG-003 · T-BLOG-003-FUNC-001
    @feature("F-BLOG-003")
    def test_tag_list_of_seed_blog(self):
        links = [(h.text(a), a["href"]) for a in h.soup(self.get("/blog/")).select(".blog-tags a")]
        self.assertEqual(links, [(t, f"/blog/tags/{t}") for t in SEED_TAGS])   # 이름순 · 끝 슬래시 없음

    # 기능: 태그별 글 · F-BLOG-004 · T-BLOG-004-FUNC-001
    @feature("F-BLOG-004")
    def test_posts_by_tag(self):
        cases = [
            Case("yeast", "N", {"url": "/blog/tags/yeast/"},
                 {"titles": ["Tracking Wild Yeast", "Bread and Circuses", "The Joy of (Baking) Soda"]},
                 "대표값: 글 트리 순서"),
            Case("baking", "N", {"url": "/blog/tags/baking/"}, {"titles": ["The Greatest Thing Since Sliced Bread"]},
                 "최소(1개)"),
        ]

        def body(c):
            s = h.soup(self.get(c.given["url"]))
            self.assertEqual([t for t, _ in post_cards(s)], c.expect["titles"])
            self.assertIn(f"Viewing all blog posts by {c.name}", h.text(s.select_one("main")))
        run_cases(self, cases, body)

    # 기능: 태그 화면의 페이지 맥락 없음 · F-BLOG-004 · T-BLOG-004-INT-001
    @feature("F-BLOG-004")
    def test_tag_page_has_no_page_context(self):
        s = h.soup(self.get("/blog/tags/yeast/"))
        self.assertEqual(h.title_tag(s), "Wagtail demo bakery")          # 제목 머리글 없음 (C-06)
        self.assertEqual(h.breadcrumb(s), [])
        self.assertEqual(len(s.select(".blog-tags a")), 0)
        self.assertEqual(len(h.menu_items(s)), 6)                          # 메뉴는 있다

    # 기능: 태그 이동 · F-BLOG-005 · T-BLOG-005-FUNC-001
    @feature("F-BLOG-005")
    def test_unknown_or_missing_tag_redirects(self):
        cases = [
            Case("unknown", "E", {"url": "/blog/tags/nope/"},
                 {"to": "/blog/", "messages": ['There are no blog posts tagged with "nope"']}, "대표"),
            Case("wrong-case", "E", {"url": "/blog/tags/YEAST/"},
                 {"to": "/blog/", "messages": ['There are no blog posts tagged with "YEAST"']}, "대소문자 구분"),
            Case("no-slug", "M", {"url": "/blog/tags/"}, {"to": "/blog/", "messages": []}, "슬러그 없음: 안내 없이 이동"),
        ]

        def body(c):
            r = self.get(c.given["url"])
            self.assertEqual((r.status_code, r["Location"]), (302, c.expect["to"]))
            self.assertEqual(messages(self.get(c.expect["to"])), c.expect["messages"])
        run_cases(self, cases, body)

    # 기능: 태그 슬러그 형식 오류 · F-BLOG-004 · T-BLOG-004-FUNC-002
    @feature("F-BLOG-004")
    def test_tag_slug_with_space_is_not_found(self):
        self.assertEqual(self.get("/blog/tags/ye ast/").status_code, 404)

    # 기능: 블로그 글 상세 · F-BLOG-006 · T-BLOG-006-FUNC-001
    @feature("F-BLOG-006")
    def test_detail_of_seed_post(self):
        s = h.soup(self.get("/blog/wild-yeast/"))
        self.assertEqual(h.text(s.select_one("h1")), "Tracking Wild Yeast")
        self.assertEqual(h.texts(s.select(".author")), ["Roberta Johnson"])
        self.assertEqual(h.text(s.select_one(".blog-byline")), "Jan. 12, 2019")
        self.assertEqual([(h.text(a), a["href"]) for a in s.select("main a.btn")],
                         [("yeast", "/blog/tags/yeast"), ("fermentation", "/blog/tags/fermentation")])
        self.assertTrue(h.text(s.select_one(".intro")).startswith("Yeasts, with their single-celled growth habit"))
        self.assertEqual(self.get("/blog/nope/").status_code, 404)


class BlogTreeTests(TreeCase):

    # 기능: 블로그 목록 · F-BLOG-001 · T-BLOG-001-FUNC-002
    @feature("F-BLOG-001")
    def test_list_order_and_authors(self):
        def body(c):
            for title, date, authors in c.given["posts"]:
                fa.make_blog(self.tree.blog, title, date_published=date,
                             authors=[fa.make_person(a, "X") for a in authors])
            s = h.soup(self.get("/blog/"))
            self.assertEqual(post_cards(s), c.expect["cards"])

        cases = [
            Case("by-date-desc", "N", {"posts": [("Old", D(2020, 1, 1), ["Ann"]), ("New", D(2020, 3, 1), ["Bob"]),
                                                  ("Mid", D(2020, 2, 1), ["Ann"])]},
                 {"cards": [("New", "March 1, 2020 by Bob X"), ("Mid", "Feb. 1, 2020 by Ann X"),
                            ("Old", "Jan. 1, 2020 by Ann X")]}, "발행일 최신순(만든 순서가 아니다)"),
            Case("two-authors", "N", {"posts": [("Duo", D(2020, 1, 1), ["Ann", "Bob"])]},
                 {"cards": [("Duo", "Jan. 1, 2020 by Ann X, Bob X")]}, "저자 둘은 쉼표로 잇는다"),
            Case("no-date", "M", {"posts": [("Undated", None, ["Ann"])]}, {"cards": [("Undated", "Ann X")]},
                 "발행일이 없으면 날짜와 「by」가 빠진다"),
        ]
        run_cases(self, cases, body)

    # 기능: 블로그 목록 (게시 취소) · F-BLOG-001 · T-BLOG-001-FUNC-003
    @feature("F-BLOG-001")
    def test_unpublished_post_leaves_list(self):
        fa.make_blog(self.tree.blog, "Shown")
        fa.unpublish(fa.make_blog(self.tree.blog, "Hidden"))
        self.assertEqual([t for t, _ in post_cards(h.soup(self.get("/blog/")))], ["Shown"])

    # 기능: 글 없음 안내 · F-BLOG-002 · T-BLOG-002-FUNC-001
    @feature("F-BLOG-002")
    def test_empty_blog_shows_notice(self):
        cases = [
            Case("zero", "M", {"n": 0}, {"cards": 0, "notice": True}, "경계 0"),
            Case("one", "B", {"n": 1}, {"cards": 1, "notice": False}, "경계 1"),
        ]

        def body(c):
            for i in range(c.given["n"]):
                fa.make_blog(self.tree.blog, f"Post {i}")
            s = h.soup(self.get("/blog/"))
            self.assertEqual(len(s.select(".blog-list-item")), c.expect["cards"])
            self.assertEqual("too busy baking" in h.text(s.select_one(".blog-list")), c.expect["notice"])
        run_cases(self, cases, body)

    # 기능: 태그 목록 · F-BLOG-003 · T-BLOG-003-FUNC-002
    @feature("F-BLOG-003")
    def test_tag_list_variants(self):
        def body(c):
            for i, tags in enumerate(c.given["tags_per_post"]):
                fa.make_blog(self.tree.blog, f"Post {i}", tags=tags, live=c.given.get("live", True))
            self.assertEqual(h.texts(h.soup(self.get("/blog/")).select(".blog-tags a")), c.expect["tags"])

        cases = [
            Case("shared-once", "N", {"tags_per_post": [["b", "a"], ["a", "c"]]}, {"tags": ["a", "b", "c"]},
                 "같은 태그는 한 번, 이름순"),
            Case("no-tags", "M", {"tags_per_post": [[], []]}, {"tags": []}, "태그가 하나도 없으면 영역이 없다"),
            Case("only-unpublished", "S", {"tags_per_post": [["a"]], "live": False}, {"tags": []},
                 "공개된 글에 붙은 태그만 보인다"),
        ]
        run_cases(self, cases, body)

    # 기능: 태그별 글 (게시 취소) · F-BLOG-004 · T-BLOG-004-FUNC-003
    @feature("F-BLOG-004")
    def test_tag_page_skips_unpublished(self):
        fa.make_blog(self.tree.blog, "Shown", tags=["x"])
        fa.unpublish(fa.make_blog(self.tree.blog, "Hidden", tags=["x"]))
        self.assertEqual([t for t, _ in post_cards(h.soup(self.get("/blog/tags/x/")))], ["Shown"])

    # 기능: 태그 이동 (태그는 있고 공개 글이 없음) · F-BLOG-005 · T-BLOG-005-FUNC-002
    @feature("F-BLOG-005")
    def test_tag_with_only_unpublished_posts(self):
        fa.unpublish(fa.make_blog(self.tree.blog, "Hidden", tags=["x"]))
        r = self.get("/blog/tags/x/")
        self.assertEqual(r.status_code, 200)    # 태그 자체는 있으므로 이동하지 않고 빈 목록을 보여 준다
        self.assertEqual(len(h.soup(r).select(".blog-list-item")), 0)

    # 기능: 블로그 글 상세 · F-BLOG-006 · T-BLOG-006-FUNC-002
    @feature("F-BLOG-006")
    def test_detail_variants(self):
        def body(c):
            post = fa.make_blog(self.tree.blog, "Detail post", **c.given)
            s = h.soup(self.get(post.url))
            self.assertEqual(h.texts(s.select(".author")), c.expect["authors"])
            self.assertEqual(sorted(h.texts(s.select("main a.btn"))), c.expect["tags"])

        cases = [
            Case("full", "N", {"authors": [fa.make_person("Ann", "X")], "tags": ["a", "b"]},
                 {"authors": ["Ann X"], "tags": ["a", "b"]}, "대표. 태그 링크의 순서는 저장소가 정하므로 이름순으로 맞춰 비교한다"),
            Case("no-tags", "M", {"authors": [fa.make_person("Ann", "X")], "tags": []},
                 {"authors": ["Ann X"], "tags": []}, "태그 없음"),
            Case("no-authors", "M", {"authors": [], "tags": []}, {"authors": [], "tags": []},
                 "저자 0명(관리 화면은 1명 이상을 요구)"),
        ]
        run_cases(self, cases, body)
