"""GALLERY — 갤러리 (F-GALLERY-001 · 002). 기대값은 docs/FEATURE_CHECKLIST.md 5-E의 표다."""
from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.features import feature


def captions(s):
    return h.texts(s.select(".gallery-figure figcaption"))


class GallerySeedTests(SeedCase):

    # 기능: 갤러리 이미지 목록 · F-GALLERY-001 · T-GALLERY-001-FUNC-001
    @feature("F-GALLERY-001")
    def test_gallery_of_seed_collection(self):
        caps = captions(h.soup(self.get("/gallery/")))
        self.assertEqual(len(caps), 11)
        self.assertEqual(caps[:3], ["Breads 1", "Breads 2", "Breads 3"])

    # 기능: 갤러리 히어로 · 소개문 · F-GALLERY-002 · T-GALLERY-002-FUNC-001
    @feature("F-GALLERY-002")
    def test_intro_of_seed_gallery(self):
        s = h.soup(self.get("/gallery/"))
        self.assertTrue(h.text(s.select_one(".intro")).startswith("Some of our best-baked images"))


class GalleryTreeTests(TreeCase):

    # 기능: 갤러리 이미지 목록 · F-GALLERY-001 · T-GALLERY-001-FUNC-002
    @feature("F-GALLERY-001")
    def test_gallery_variants(self):
        def body(c):
            collection = fa.make_collection("Shelf") if c.given["collection"] else None
            if collection is not None:
                fa.make_collection_images(collection, c.given["images"])
            fa.make_image("Outside the shelf")     # 다른 컬렉션(루트)의 이미지는 안 보인다
            fa.configure_gallery(self.tree.gallery, collection=collection)
            caps = captions(h.soup(self.get("/gallery/")))
            self.assertEqual(sorted(caps), sorted(c.expect["captions"]))

        cases = [
            Case("three", "N", {"collection": True, "images": 3}, {"captions": ["Pic 1", "Pic 2", "Pic 3"]},
                 "컬렉션의 이미지가 제목(캡션)과 함께 나온다"),
            Case("one", "B", {"collection": True, "images": 1}, {"captions": ["Pic 1"]}, "경계 1"),
            Case("empty-collection", "M", {"collection": True, "images": 0}, {"captions": []}, "경계 0"),
            Case("no-collection", "M", {"collection": False, "images": 0}, {"captions": []}, "컬렉션 미지정: 200, 그림 없음"),
        ]
        run_cases(self, cases, body)

    # 기능: 갤러리 정합성 · F-GALLERY-001 · T-GALLERY-001-INT-001
    @feature("F-GALLERY-001")
    def test_gallery_follows_collection_changes(self):
        """컬렉션에 이미지를 더하면 갤러리 그림이 같은 수만큼 늘어난다 (C-07)."""
        shelf = fa.make_collection("Shelf")
        fa.make_collection_images(shelf, 2)
        fa.configure_gallery(self.tree.gallery, collection=shelf)
        before = len(captions(h.soup(self.get("/gallery/"))))
        fa.make_image("One more", collection=shelf)
        self.assertEqual((before, len(captions(h.soup(self.get("/gallery/"))))), (2, 3))

    # 기능: 갤러리 히어로 · 소개문 · F-GALLERY-002 · T-GALLERY-002-FUNC-002
    @feature("F-GALLERY-002")
    def test_intro_variants(self):
        def body(c):
            fa.configure_gallery(self.tree.gallery, introduction=c.given["intro"])
            s = h.soup(self.get("/gallery/"))
            self.assertEqual(h.text(s.select_one(".intro")), c.expect["intro"])

        cases = [
            Case("with-intro", "N", {"intro": "Our best."}, {"intro": "Our best."}, "소개문이 있으면 보인다"),
            Case("no-intro", "M", {"intro": ""}, {"intro": None}, "소개문이 없으면 문단이 없다"),
        ]
        run_cases(self, cases, body)
