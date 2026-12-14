"""API — 외부 연동 API · 사이트맵 (F-API-001 ~ 007). 기대값은 docs/FEATURE_CHECKLIST.md의 API 표다."""
from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers.cases import Case, run_cases
from .helpers.features import feature
from .helpers.site import api_total, sitemap_count

PAGES = "/api/v2/pages/"
ORIGIN = "http://127.0.0.1:8000"
PAGE_META_KEYS = ["detail_url", "first_published_at", "html_url", "locale", "slug", "type"]
DETAIL_META_KEYS = ["alias_of", "detail_url", "first_published_at", "html_url", "locale", "parent",
                    "search_description", "seo_title", "show_in_menus", "slug", "type"]
LIMIT_MAX = "limit cannot be higher than 20"
LIMIT_BAD = "limit must be a positive integer"


class ApiSeedTests(SeedCase):

    # 기능: 페이지 목록 API · F-API-001 · T-API-001-FUNC-001
    @feature("F-API-001")
    def test_page_list_of_seed_site(self):
        j = self.get(PAGES).json()
        self.assertEqual(j["meta"]["total_count"], 30)                # 루트 페이지는 빠진다(전체 31)
        self.assertEqual(len(j["items"]), 20)                         # 기본 쪽 크기 20
        item = j["items"][0]
        self.assertEqual(sorted(item), ["id", "meta", "title"])
        self.assertEqual(sorted(item["meta"]), PAGE_META_KEYS)
        self.assertTrue(item["meta"]["detail_url"].startswith(f"{ORIGIN}/api/v2/pages/"))   # 주소의 바탕은 사이트 설정(C-02)
        self.assertTrue(item["meta"]["html_url"].startswith(ORIGIN))

    # 기능: 페이지 상세 API · F-API-002 · T-API-002-FUNC-001
    @feature("F-API-002")
    def test_page_detail_of_seed_site(self):
        listed = self.get(PAGES, {"slug": "wild-yeast"}).json()["items"][0]
        d = self.get(f"{PAGES}{listed['id']}/").json()
        self.assertEqual(sorted(d), ["id", "meta", "title"])
        self.assertEqual((d["title"], d["meta"]["type"], d["meta"]["slug"]),
                         ("Tracking Wild Yeast", "blog.BlogPage", "wild-yeast"))
        self.assertEqual(sorted(d["meta"]), DETAIL_META_KEYS)
        self.assertEqual(d["meta"]["html_url"], f"{ORIGIN}/blog/wild-yeast/")
        self.assertEqual(d["meta"]["parent"]["meta"]["type"], "blog.BlogIndexPage")

    # 기능: 페이지 API 조회 조건 · F-API-003 · T-API-003-FUNC-001
    @feature("F-API-003")
    def test_page_list_filters(self):
        cases = [
            Case("type-bread", "N", {"q": {"type": "breads.BreadPage"}}, {"total": 11}, "종류: 빵"),
            Case("type-blog", "N", {"q": {"type": "blog.BlogPage"}}, {"total": 6}, "종류: 블로그 글"),
            Case("type-location", "N", {"q": {"type": "locations.LocationPage"}}, {"total": 6}, "종류: 지점"),
            Case("slug", "B", {"q": {"slug": "wild-yeast"}}, {"total": 1, "titles": ["Tracking Wild Yeast"]},
                 "슬러그 하나"),
            Case("search", "N", {"q": {"search": "bread"}}, {"total": 5}, "검색어(올리기 전 6 → 5: Bagel은 옛 엔진의 id 충돌 오검출, 사용자 승인)"),
            Case("limit-offset", "B", {"q": {"limit": 3, "offset": 2}},
                 {"total": 30, "titles": ["Anadama", "Anpan", "Appam"]}, "쪽 자르기: 전체 수는 그대로"),
            Case("limit-20", "B-", {"q": {"limit": 20}}, {"total": 30, "count": 20}, "한도(20)는 받는다"),
            Case("order-desc", "N", {"q": {"order": "-title", "limit": 3}},
                 {"total": 30, "titles": ["Welcome to the Wagtail Bakery!", "Vik", "Tracking Wild Yeast"]}, "제목 역순"),
            Case("fields", "N", {"q": {"fields": "title,slug", "limit": 1}}, {"total": 30, "count": 1}, "필드 지정"),
        ]

        def body(c):
            j = self.get(PAGES, c.given["q"]).json()
            self.assertEqual(j["meta"]["total_count"], c.expect["total"])
            if "titles" in c.expect:
                self.assertEqual([i["title"] for i in j["items"]], c.expect["titles"])
            if "count" in c.expect:
                self.assertEqual(len(j["items"]), c.expect["count"])
        run_cases(self, cases, body)

    # 기능: 이미지 API · F-API-004 · T-API-004-FUNC-001
    @feature("F-API-004")
    def test_image_list_of_seed_site(self):
        j = self.get("/api/v2/images/").json()
        self.assertEqual(j["meta"]["total_count"], 37)
        item = j["items"][0]
        self.assertEqual(sorted(item), ["id", "meta", "title"])
        self.assertEqual(sorted(item["meta"]), ["detail_url", "download_url", "tags", "type"])
        self.assertEqual(item["meta"]["type"], "wagtailimages.Image")
        self.assertEqual(item["meta"]["download_url"], "/media/original_images/roberta_johnson.jpeg")
        one = self.get(f"/api/v2/images/{item['id']}/")
        self.assertEqual((one.status_code, one.json()["title"]), (200, item["title"]))

    # 기능: 문서 API · F-API-005 · T-API-005-FUNC-001
    @feature("F-API-005")
    def test_document_list_is_empty(self):
        self.assertEqual(self.get("/api/v2/documents/").json(), {"meta": {"total_count": 0}, "items": []})

    # 기능: 사이트맵 · F-API-006 · T-API-006-FUNC-001
    @feature("F-API-006")
    def test_sitemap_of_seed_site(self):
        r = self.get("/sitemap.xml")
        self.assertEqual((r.status_code, r["Content-Type"].split(";")[0]), (200, "application/xml"))
        body = r.content.decode()
        self.assertEqual(body.count("<url>"), 30)
        self.assertIn(f"<loc>{ORIGIN}/</loc>", body)
        self.assertIn(f"<loc>{ORIGIN}/blog/wild-yeast/</loc>", body)

    # 기능: 잘못된 요청 · F-API-007 · T-API-007-FUNC-001
    @feature("F-API-007")
    def test_bad_requests(self):
        def case(name, kind, url, q, status, message, why):
            return Case(name, kind, {"url": url, "q": q}, {"status": status, "message": message}, why)

        cases = [
            case("unknown-type", "E", PAGES, {"type": "nope.X"}, 400, "type doesn't exist", "없는 종류"),
            case("limit-1000", "B+", PAGES, {"limit": 1000}, 400, LIMIT_MAX, "한도 초과"),
            case("limit-21", "B+", PAGES, {"limit": 21}, 400, LIMIT_MAX, "한도 +1"),
            case("limit-text", "E", PAGES, {"limit": "abc"}, 400, LIMIT_BAD, "숫자가 아닌 limit"),
            case("limit-negative", "E", PAGES, {"limit": -1}, 400, LIMIT_BAD, "음수 limit"),
            case("offset-negative", "E", PAGES, {"offset": -1}, 400, "offset must be a positive integer", "음수 offset"),
            case("unknown-param", "E", PAGES, {"foo": 1}, 400,
                 "query parameter is not an operation or a recognised field: foo", "모르는 조건"),
            case("page-404", "E", f"{PAGES}99999/", {}, 404, "No Page matches the given query.", "없는 페이지"),
            case("image-404", "E", "/api/v2/images/99999/", {}, 404, "No Image matches the given query.", "없는 이미지"),
            case("document-404", "E", "/api/v2/documents/1/", {}, 404, "No Document matches the given query.", "없는 문서"),
        ]

        def body(c):
            r = self.get(c.given["url"], c.given["q"])
            self.assertEqual((r.status_code, r.json()), (c.expect["status"], {"message": c.expect["message"]}))
        run_cases(self, cases, body)


class ApiTreeTests(TreeCase):

    # 기능: 정합성 · F-API-001 · T-API-001-INT-001
    @feature("F-API-001", "F-API-002", "F-API-006")
    def test_unpublish_removes_page_from_api_and_sitemap(self):
        """글을 게시 취소하면 목록 API · 상세 API · 사이트맵에서 함께 사라진다 (C-02)."""
        post = fa.make_blog(self.tree.blog, "Api post")
        before = (api_total(self, PAGES), sitemap_count(self), self.get(f"{PAGES}{post.pk}/").status_code)
        fa.unpublish(post)
        after = (api_total(self, PAGES), sitemap_count(self), self.get(f"{PAGES}{post.pk}/").status_code)
        self.assertEqual((before[0] - 1, before[1] - 1, before[2], after[2]),
                         (after[0], after[1], 200, 404))

    # 기능: 정합성 · F-API-003 · T-API-003-INT-001
    @feature("F-API-001", "F-API-003")
    def test_new_page_shows_in_type_filter(self):
        before = api_total(self, PAGES + "?type=breads.BreadPage")
        fa.make_bread(self.tree.breads, "Api bread")
        self.assertEqual(api_total(self, PAGES + "?type=breads.BreadPage"), before + 1)
