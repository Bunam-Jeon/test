"""SEARCH — 사이트 검색 (F-SEARCH-001 ~ ). 기대값은 docs/FEATURE_CHECKLIST.md의 검색 표다."""
from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.compat import Query
from .helpers.features import feature

URL = "/search/"
# 2026-12-14 올리기 단계 4: 옛 검색 엔진은 이미지 「Rye Bread」(id 39)를 같은 번호의 빵 「Bagel」(id 39)로 잘못 이어
# "bread" 검색에 Bagel을 냈다(제목 · 본문에 bread가 없다). 새 엔진은 모델을 구분해 Bagel을 빼므로 기대값에서 뺐다(사용자 승인).
BREAD_HITS = ["Bread Black bread", "Blog post: Bread and Circuses",
              "Blog post: The Great Icelandic Baking Show", "Blog post: The Joy of (Baking) Soda",
              "Blog post: The Greatest Thing Since Sliced Bread"]
ICELAND_HITS = ["Location: Hof", "Location: Reykjavik", "Location: Vik", "Location: Selfoss", "Location: Höfn",
                "Location: Akranes", "Blog post: The Great Icelandic Baking Show"]
NONE = "No results found"


def results(s):
    return h.texts(s.select("main li h4"))


def stored(query):
    return {q.query_string: q.hits for q in Query.objects.all()}.get(query)


class SearchSeedTests(SeedCase):

    # 기능: 검색 결과 · 결과 없음 · F-SEARCH-002 · F-SEARCH-003 · T-SEARCH-002-FUNC-001
    @feature("F-SEARCH-002", "F-SEARCH-003")
    def test_results_of_seed_site(self):
        cases = [
            Case("bread", "N", {"q": "bread"}, {"hits": BREAD_HITS}, "빵 · 블로그 글 제목에서 찾는다(페이지 트리 순서)"),
            Case("upper-case", "E", {"q": "BREAD"}, {"hits": BREAD_HITS}, "대소문자 무관"),
            Case("iceland", "N", {"q": "iceland"}, {"hits": ICELAND_HITS}, "지점 · 글에서 찾는다"),
            Case("wild", "B", {"q": "wild"}, {"hits": ["Blog post: Tracking Wild Yeast"]}, "결과 1개"),
            Case("accent", "E", {"q": "Höfn"}, {"hits": ["Location: Höfn"]}, "악센트 포함"),
            Case("no-accent", "E", {"q": "hofn"}, {"hits": ["Location: Höfn"]}, "악센트 없이도 찾는다"),
            Case("address", "N", {"q": "Laugavegur"}, {"hits": ["Location: Reykjavik"]}, "주소 항목에서도 찾는다"),
            Case("two-words", "E", {"q": "bread bake"}, {"hits": []}, "두 낱말은 모두 든 문서만(없으면 빈 결과)", "S-10"),
            Case("no-match", "M", {"q": "zzzxxx"}, {"hits": []}, "결과 없음"),
        ]

        def body(c):
            s = h.soup(self.get(URL, {"q": c.given["q"]}))
            self.assertEqual(results(s), c.expect["hits"])
            if not c.expect["hits"]:
                self.assertIn(NONE, h.text(s.select_one("main")))
        run_cases(self, cases, body)

    # 기능: 검색어 없음 · F-SEARCH-001 · T-SEARCH-001-FUNC-001
    @feature("F-SEARCH-001")
    def test_empty_query(self):
        cases = [
            Case("empty", "M", {"get": {"q": ""}}, {"text": "You didn’t search for anything!"}, "빈 검색어"),
            Case("no-param", "M", {"get": {}}, {"text": "You didn’t search for anything!"}, "검색어 자체가 없다"),
        ]

        def body(c):
            before = Query.objects.count()          # 초기 데이터에 검색어 기록이 이미 있다
            r = self.get(URL, c.given["get"])
            self.assertEqual(r.status_code, 200)
            self.assertIn(c.expect["text"], h.text(h.soup(r).select_one("main")))
            self.assertEqual(Query.objects.count(), before)    # 기록하지 않는다
        run_cases(self, cases, body)

    # 기능: 검색어 기록 · F-SEARCH-005 · T-SEARCH-005-FUNC-001
    @feature("F-SEARCH-005")
    def test_query_hits_are_recorded(self):
        self.get(URL, {"q": "Höfn"})
        self.get(URL, {"q": "höfn"})
        self.get(URL, {"q": "zzzxxx"})                 # 결과가 없어도 기록한다
        self.assertEqual((stored("höfn"), stored("zzzxxx")), (2, 1))   # 소문자로 모아 센다

    # 기능: 공백 검색어 오류 · F-SEARCH-006 · T-SEARCH-006-FUNC-001
    @feature("F-SEARCH-006")
    def test_whitespace_query_breaks_the_page(self):
        self.client.raise_request_exception = False
        r = self.get(URL, {"q": " "})
        self.assertEqual(r.status_code, 500)     # 공백만 넣으면 서버 오류(S-02)


class SearchTreeTests(TreeCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.breads = [fa.make_bread(cls.tree.breads, f"Zzbread {i:02d}") for i in range(1, 13)]
        fa.reindex()

    # 기능: 검색 결과 쪽 나누기 · F-SEARCH-004 · T-SEARCH-004-FUNC-001
    @feature("F-SEARCH-004")
    def test_paging(self):
        cases = [
            Case("page-1", "B", {"page": "1"}, {"n": 10, "first": "Bread Zzbread 01"}, "첫 쪽은 10개"),
            Case("page-2", "B+", {"page": "2"}, {"n": 2, "first": "Bread Zzbread 11"}, "나머지 2개"),
            Case("page-99", "E", {"page": "99"}, {"n": 2, "first": "Bread Zzbread 11"}, "범위 밖은 마지막 쪽"),
            Case("page-abc", "E", {"page": "abc"}, {"n": 10, "first": "Bread Zzbread 01"}, "숫자가 아니면 첫 쪽"),
            Case("no-page", "N", {}, {"n": 10, "first": "Bread Zzbread 01"}, "쪽 번호 없음"),
        ]

        def body(c):
            r = self.get(URL, {"q": "zzbread", **c.given})
            self.assertEqual(r.status_code, 200)
            got = results(h.soup(r))
            self.assertEqual((len(got), got[0]), (c.expect["n"], c.expect["first"]))
        run_cases(self, cases, body)

    # 기능: 검색 결과 (게시 취소) · F-SEARCH-002 · T-SEARCH-002-FUNC-002
    @feature("F-SEARCH-002")
    def test_unpublished_page_is_not_found(self):
        hidden = fa.make_blog(self.tree.blog, "Zzhidden post")
        fa.make_blog(self.tree.blog, "Zzshown post")
        fa.reindex()
        before = results(h.soup(self.get(URL, {"q": "zzhidden"})))
        fa.unpublish(hidden)
        fa.reindex()
        after = results(h.soup(self.get(URL, {"q": "zzhidden"})))
        self.assertEqual((before, after), (["Blog post: Zzhidden post"], []))
