"""BREADS — 빵 목록 · 빵 상세 (F-BREADS-001 ~ 005). 기대값은 docs/FEATURE_CHECKLIST.md 5-B의 표다."""
from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.features import feature

SEED_ORDER = ["Bolani", "Black bread", "Bhakri", "Bazin", "Bammy", "Baguette", "Bagel", "Arepa", "Appam",
              "Anpan", "Anadama"]


def card_titles(s):
    return h.texts(s.select(".bread-list-item h2"))


class BreadsSeedTests(SeedCase):

    # 기능: 빵 목록 · F-BREADS-001 · T-BREADS-001-FUNC-001
    @feature("F-BREADS-001")
    def test_list_of_seed_breads(self):
        s = h.soup(self.get("/breads/"))
        self.assertEqual(card_titles(s), SEED_ORDER)
        first = s.select_one(".bread-list-item")
        self.assertEqual(h.text(first.select_one(".bread-meta")), "Origin Afghanistan Type Flatbread")
        self.assertEqual(first["href"], "/breads/bolani/")

    # 기능: 빵 목록 쪽 나누기 (한 쪽) · F-BREADS-002 · T-BREADS-002-FUNC-001
    @feature("F-BREADS-002")
    def test_seed_breads_fit_on_one_page(self):
        cases = [Case(f"page={q!r}", "B-" if q == "" else "E", {"q": q}, {"cards": 11},
                      "빵 11개는 한 쪽(12개 한도 −1). 어떤 쪽 번호도 같은 쪽")
                 for q in ("", "1", "2", "99", "abc", "-1", "0")]
        run_cases(self, cases, lambda c: self.assertEqual(
            len(h.soup(self.get("/breads/", {"page": c.given["q"]} if c.given["q"] else None))
                .select(".bread-list-item")), c.expect["cards"]))

    # 기능: 빵 목록 쪽 이동 링크 · F-BREADS-003 · T-BREADS-003-FUNC-001
    @feature("F-BREADS-003")
    def test_seed_pagination_on_one_page(self):
        s = h.soup(self.get("/breads/"))
        self.assertEqual(h.text(s.select_one(".pagination")), "previous 1 (current) next")
        self.assertEqual(h.pagination_hrefs(s), [None, None])   # 이전 · 다음은 링크 없는 비활성

    # 기능: 빵 상세 · F-BREADS-004 · T-BREADS-004-FUNC-001
    @feature("F-BREADS-004")
    def test_detail_of_seed_bread(self):
        cases = [
            Case("anadama", "N", {"url": "/breads/anadama-bread/"}, {"status": 200}, "대표값"),
            Case("unknown", "E", {"url": "/breads/nope/"}, {"status": 404}, "없는 주소"),
        ]

        def body(c):
            self.assertEqual(self.get(c.given["url"]).status_code, c.expect["status"])
        run_cases(self, cases, body)
        s = h.soup(self.get("/breads/anadama-bread/"))
        self.assertEqual(h.text(s.select_one("h1")), "Anadama")
        self.assertTrue(h.text(s.select_one(".introduction")).startswith(
            "It is not readily agreed exactly when or where"))
        self.assertEqual({i["src"] for i in s.select(".bread-detail img")},
                         {s.select_one(".bread-detail img")["src"]})            # 같은 이미지가 두 자리(큰 · 작은 화면)에
        self.assertIn(".width-500", s.select_one(".bread-detail img")["src"])      # 너비 500 변환본

    # 기능: 빵 속성 · F-BREADS-005 · T-BREADS-005-FUNC-001
    @feature("F-BREADS-005")
    def test_meta_of_seed_breads(self):
        cases = [
            Case("anadama", "N", {"slug": "anadama-bread"},
                 {"meta": [("Origin", "United States (New England)"), ("Type", "Yeast bread")]}, "대표값"),
            Case("anpan", "N", {"slug": "anpan"}, {"meta": [("Origin", "Japan"), ("Type", "Sweet bun")]}, "값 다양성"),
            Case("bolani", "N", {"slug": "bolani"}, {"meta": [("Origin", "Afghanistan"), ("Type", "Flatbread")]}, "값 다양성"),
            Case("bagel", "N", {"slug": "bagel"},
                 {"meta": [("Origin", "Polish/Ashkenazi Jewish"), ("Type", "Yeast bread")]}, "값 다양성"),
        ]

        def body(c):
            s = h.soup(self.get(f"/breads/{c.given['slug']}/"))
            self.assertEqual([(h.text(li.h4), h.text(li.p)) for li in s.select(".bread-meta > li")], c.expect["meta"])
        run_cases(self, cases, body)


class BreadsTreeTests(TreeCase):

    # 기능: 빵 목록 · F-BREADS-001 · T-BREADS-001-FUNC-002
    @feature("F-BREADS-001")
    def test_list_variants(self):
        def make(c):
            g = c.given
            if "titles" in g:     # 처음 공개한 시각이 이 순서로 늦어진다
                for t in g["titles"]:
                    fa.make_bread(self.tree.breads, t)
            if g.get("full"):
                fa.make_bread(self.tree.breads, "Full", origin="Spain", bread_type="Flat")
            if g.get("bare"):
                fa.make_bread(self.tree.breads, "Bare")
            if g.get("noimage"):
                fa.make_bread(self.tree.breads, "Pictureless", image=None)
            if g.get("unpublished"):
                fa.unpublish(fa.make_bread(self.tree.breads, "Hidden"))

        cases = [
            Case("newest-first", "N", {"titles": ["First", "Second", "Third"]}, {"titles": ["Third", "Second", "First"]},
                 "처음 공개한 시각의 최신이 먼저"),
            Case("meta-shown", "N", {"full": True}, {"meta": {"Full": "Origin Spain Type Flat"}}, "원산지 · 종류가 있으면 보인다"),
            Case("meta-missing", "M", {"bare": True}, {"meta": {"Bare": ""}}, "원산지 · 종류가 없으면 그 줄이 없다"),
            Case("image-missing", "M", {"noimage": True}, {"srcs": {"Pictureless": ""}}, "이미지가 없으면 빈 src (S-07)", "S-07"),
            Case("none", "M", {}, {"titles": []}, "경계 0"),
            Case("unpublished", "S", {"unpublished": True, "titles": ["Shown"]}, {"titles": ["Shown"]}, "게시 취소한 빵은 빠진다"),
        ]

        def body(c):
            make(c)
            s = h.soup(self.get("/breads/"))
            if "titles" in c.expect:
                self.assertEqual(card_titles(s), c.expect["titles"])
            for title, meta in c.expect.get("meta", {}).items():
                card = [a for a in s.select(".bread-list-item") if h.text(a.h2) == title][0]
                self.assertEqual(h.text(card.select_one(".bread-meta")), meta)
            for title, src in c.expect.get("srcs", {}).items():
                card = [a for a in s.select(".bread-list-item") if h.text(a.h2) == title][0]
                self.assertEqual(card.img["src"], src)
        run_cases(self, cases, body)

    # 기능: 빵 목록 쪽 나누기 · F-BREADS-002 · T-BREADS-002-FUNC-002
    @feature("F-BREADS-002")
    def test_page_split(self):
        def body(c):
            for i in range(c.given["n"]):
                fa.make_bread(self.tree.breads, f"Loaf {i:02d}")
            s = h.soup(self.get("/breads/", {"page": c.given["page"]} if c.given["page"] is not None else None))
            self.assertEqual(len(s.select(".bread-list-item")), c.expect["cards"])
            self.assertEqual(h.text(s.select_one(".pagination li.active")), f"{c.expect['current']} (current)")

        cases = [
            Case("12-default", "B", {"n": 12, "page": None}, {"cards": 12, "current": 1}, "한도 12: 한 쪽"),
            Case("13-page1", "B+", {"n": 13, "page": None}, {"cards": 12, "current": 1}, "한도 +1: 12개 + 1개"),
            Case("13-page2", "B+", {"n": 13, "page": 2}, {"cards": 1, "current": 2}, "마지막 쪽의 최소 크기"),
            Case("13-page3", "E", {"n": 13, "page": 3}, {"cards": 1, "current": 2}, "범위를 넘으면 마지막 쪽"),
            Case("13-page0", "E", {"n": 13, "page": 0}, {"cards": 1, "current": 2}, "0도 범위 밖: 마지막 쪽"),
            Case("13-page99", "E", {"n": 13, "page": 99}, {"cards": 1, "current": 2}, "범위 밖"),
            Case("13-pageabc", "E", {"n": 13, "page": "abc"}, {"cards": 12, "current": 1}, "숫자가 아니면 1쪽"),
            Case("30-page3", "E", {"n": 30, "page": 3}, {"cards": 6, "current": 3}, "3쪽 이상: 마지막 쪽 6개"),
        ]
        run_cases(self, cases, body)

    # 기능: 빵 목록 쪽 이동 링크 · F-BREADS-003 · T-BREADS-003-FUNC-002
    @feature("F-BREADS-003")
    def test_pagination_links(self):
        def body(c):
            for i in range(c.given["n"]):
                fa.make_bread(self.tree.breads, f"Loaf {i:02d}")
            s = h.soup(self.get("/breads/", {"page": c.given["page"]}))
            self.assertEqual(h.pagination_hrefs(s), c.expect["hrefs"])

        cases = [
            Case("13-first", "B", {"n": 13, "page": 1}, {"hrefs": [None, "?page=&page=2", "?page=2"]},
                 "첫 쪽: 이전 비활성 · 번호 링크 · 다음", "S-04"),
            Case("13-last", "B", {"n": 13, "page": 2}, {"hrefs": ["?page=1", "?page=&page=1", None]},
                 "마지막 쪽: 다음 비활성", "S-04"),
            Case("30-last", "N", {"n": 30, "page": 3}, {"hrefs": ["?page=2", "?page=&page=1", "?page=&page=2", None]},
                 "쪽이 셋 이상", "S-04"),
        ]
        run_cases(self, cases, body)

    # 기능: 빵 상세 · F-BREADS-004 · T-BREADS-004-FUNC-002
    @feature("F-BREADS-004")
    def test_detail_variants(self):
        def body(c):
            bread = fa.make_bread(self.tree.breads, "Detail bread", introduction=c.given["intro"],
                                  image=fa.make_image() if c.given["image"] else None)
            s = h.soup(self.get(bread.url))
            self.assertEqual(h.text(s.select_one("h1")), "Detail bread")
            self.assertEqual(h.text(s.select_one(".introduction")), c.expect["intro"])
            self.assertEqual(len(s.select(".bread-detail img")) > 0, c.expect["has_image"])

        cases = [
            Case("full", "N", {"intro": "A fine loaf.", "image": True}, {"intro": "A fine loaf.", "has_image": True}, "대표"),
            Case("no-image", "M", {"intro": "A fine loaf.", "image": False}, {"intro": "A fine loaf.", "has_image": False},
                 "이미지는 선택 입력"),
            Case("no-intro", "M", {"intro": "", "image": False}, {"intro": None, "has_image": False}, "소개가 없으면 문단이 없다"),
        ]
        run_cases(self, cases, body)

    # 기능: 빵 속성 · F-BREADS-005 · T-BREADS-005-FUNC-002
    @feature("F-BREADS-005")
    def test_meta_variants(self):
        def body(c):
            bread = fa.make_bread(self.tree.breads, "Meta bread", **c.given)
            s = h.soup(self.get(bread.url))
            meta = []
            for li in s.select(".bread-meta > li"):
                items = h.texts(li.select("ul li"))
                meta.append((h.text(li.h4), items if items else h.text(li.p)))
            self.assertEqual(meta, c.expect["meta"])

        cases = [
            Case("all", "N", {"origin": "Spain", "bread_type": "Flat", "ingredients": ["Flour", "Water", "Salt"]},
                 {"meta": [("Origin", "Spain"), ("Type", "Flat"), ("Ingredients", ["Flour", "Water", "Salt"])]},
                 "재료 3개 (시드에는 재료가 있는 빵이 없다)"),
            Case("one-ingredient", "B", {"ingredients": ["Flour"]}, {"meta": [("Ingredients", ["Flour"])]}, "목록 최소"),
            Case("none", "M", {}, {"meta": []}, "속성이 모두 없으면 세 항목 모두 없다"),
        ]
        run_cases(self, cases, body)
