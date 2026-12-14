"""LOCATIONS — 지점 목록 · 지점 상세 (F-LOCATIONS-001 ~ 004). 기대값은 docs/FEATURE_CHECKLIST.md 5-D의 표다."""
import re

from django.core.exceptions import ValidationError

from . import factories as fa
from .fixtures import SeedCase, TreeCase
from .helpers import html as h
from .helpers.cases import Case, run_cases
from .helpers.features import feature, frozen_now

OPEN = "This location is currently open"
CLOSED = "Sorry, this location is currently closed"
MON = (2024, 1, 1)       # 2024-01-01은 월요일


def day(offset):
    """MON에서 offset일 뒤의 (연, 월, 일)"""
    return (2024, 1, 1 + offset)


class LocationsSeedTests(SeedCase):

    # 기능: 지점 목록 · F-LOCATIONS-001 · T-LOCATIONS-001-FUNC-001
    @feature("F-LOCATIONS-001")
    def test_list_of_seed_locations(self):
        s = h.soup(self.get("/locations/"))
        cards = [(h.text(d.select_one(".title")), h.text(d.address), d.select_one("a.btn")["href"])
                 for d in s.select(".location-list-item")]
        self.assertEqual([c[0] for c in cards],
                         ["Akranes", "Hof", "Höfn", "Reykjavik", "Selfoss", "Vik"])          # 제목 순
        self.assertEqual(cards[0], ("Akranes", "Skagabraut 43, 300 Akranes, Iceland",
                                    "https://google.com/maps/?q=64.3214253,-22.0674947"))
        self.assertEqual(cards[3][2], "https://google.com/maps/?q=64.144018, -21.950953")   # 좌표 원문 그대로(공백 포함)

    # 기능: 영업 중 · 종료 문구 · F-LOCATIONS-002 · T-LOCATIONS-002-FUNC-001
    @feature("F-LOCATIONS-002")
    def test_open_or_closed_notice(self):
        """Reykjavik: 월 09-18 · 화 09-20 · 수 06-18 · 목 09-22 · 금 09-18 · 토 09-13 · 일 휴무"""
        cases = [
            Case("mon-08:59:59", "B-", {"at": (*day(0), 8, 59, 59)}, {"notice": CLOSED}, "여는 시각 직전"),
            Case("mon-09:00:00", "B", {"at": (*day(0), 9, 0, 0)}, {"notice": OPEN}, "여는 시각(포함)"),
            Case("mon-12:00", "N", {"at": (*day(0), 12)}, {"notice": OPEN}, "정상"),
            Case("mon-18:00:00", "B", {"at": (*day(0), 18, 0, 0)}, {"notice": OPEN}, "닫는 시각(포함)"),
            Case("mon-18:00:01", "B+", {"at": (*day(0), 18, 0, 1)}, {"notice": CLOSED}, "닫는 시각 직후"),
            Case("sat-13:00:00", "B", {"at": (*day(5), 13, 0, 0)}, {"notice": OPEN}, "닫는 시각(포함), 다른 요일"),
            Case("sat-13:00:01", "B+", {"at": (*day(5), 13, 0, 1)}, {"notice": CLOSED}, "닫는 시각 직후, 다른 요일"),
            Case("sun-12:00", "S", {"at": (*day(6), 12)}, {"notice": CLOSED}, "휴무 줄(시각이 비어 있다)"),
            Case("mon-00:00", "B", {"at": (*day(0), 0)}, {"notice": CLOSED}, "자정"),
            Case("wed-12:00", "N", {"at": (*day(2), 12)}, {"notice": OPEN}, "요일 코드가 일치하는 요일은 정상"),
            Case("fri-12:00", "N", {"at": (*day(4), 12)}, {"notice": OPEN}, "요일 코드가 일치하는 요일은 정상"),
            Case("tue-12:00", "S", {"at": (*day(1), 12)}, {"notice": CLOSED},
                 "화요일은 영업시간 안이어도 닫힘으로 나온다(저장값 TUES와 TUE 불일치)", "S-01"),
            Case("thu-12:00", "S", {"at": (*day(3), 12)}, {"notice": CLOSED},
                 "목요일도 같은 이유로 닫힘(THUR와 THU)", "S-01"),
        ]

        def body(c):
            with frozen_now(*c.given["at"]):
                s = h.soup(self.get("/locations/reykjavik/"))
            self.assertEqual(h.text(s.select_one(".stand-first")), c.expect["notice"])
        run_cases(self, cases, body)

    # 기능: 영업시간 표 · F-LOCATIONS-003 · T-LOCATIONS-003-FUNC-001
    @feature("F-LOCATIONS-003")
    def test_hours_table_of_seed_locations(self):
        cases = [
            Case("reykjavik", "N", {"slug": "reykjavik"}, {"rows": [
                "MON : 9 a.m. - 6 p.m.", "TUES : 9 a.m. - 8 p.m.", "WED : 6 a.m. - 6 p.m.",
                "THUR : 9 a.m. - 10 p.m.", "FRI : 9 a.m. - 6 p.m.", "SAT : 9 a.m. - 1 p.m.", "SUN : Closed"]},
                 "대표값(요일은 저장값 그대로 TUES · THUR로 표시된다)"),
            Case("selfoss", "N", {"slug": "wellington"}, {"rows": [
                "MON : 8 a.m. - 6 p.m.", "TUES : Closed", "WED : 9 a.m. - 6 p.m.", "THUR : 9 a.m. - 6 p.m.",
                "FRI : 9 a.m. - 6 p.m.", "SAT : 7 a.m. - 1 p.m.", "SUN : Closed"]}, "휴무가 중간에 있는 경우"),
        ]

        def body(c):
            s = h.soup(self.get(f"/locations/{c.given['slug']}/"))
            self.assertEqual(h.texts(s.select("time.location-time")), c.expect["rows"])
        run_cases(self, cases, body)

    # 기능: 주소 · 지도 · F-LOCATIONS-004 · T-LOCATIONS-004-FUNC-001
    @feature("F-LOCATIONS-004")
    def test_address_and_map_of_seed_locations(self):
        cases = [
            Case("reykjavik-space", "N", {"slug": "reykjavik"}, {"lat": "64.144018", "lng": "-21.950953"}, "쉼표 뒤 공백이 있는 좌표"),
            Case("akranes-nospace", "N", {"slug": "akranes"}, {"lat": "64.3214253", "lng": "-22.0674947"}, "공백 없는 좌표"),
        ]

        def body(c):
            r = self.get(f"/locations/{c.given['slug']}/")
            lat, lng = re.search(r"lat: ([^,\n]+),\s*lng: ([^\n]+)", r.content.decode()).groups()
            self.assertEqual((lat.strip(), lng.strip()), (c.expect["lat"], c.expect["lng"]))
            self.assertEqual(h.text(h.soup(r).select_one(".location-address address")) is not None, True)
        run_cases(self, cases, body)
        self.assertEqual(h.text(h.soup(self.get("/locations/reykjavik/")).select_one(".location-address address")),
                         "Laugavegur 36, 101 Reykjavík, Iceland")


class LocationsTreeTests(TreeCase):

    # 기능: 지점 목록 (게시 취소 · 비어 있음) · F-LOCATIONS-001 · T-LOCATIONS-001-FUNC-002
    @feature("F-LOCATIONS-001")
    def test_list_variants(self):
        def body(c):
            for title, live in c.given["places"]:
                place = fa.make_location(self.tree.locations, title, week=[])
                if not live:
                    fa.unpublish(place)
            titles = h.texts(h.soup(self.get("/locations/")).select(".location-list-item .title"))
            self.assertEqual(titles, c.expect["titles"])

        cases = [
            Case("sorted-by-title", "N", {"places": [("Zed", True), ("Abe", True)]}, {"titles": ["Abe", "Zed"]}, "제목 순"),
            Case("none", "M", {"places": []}, {"titles": []}, "경계 0"),
            Case("unpublished", "S", {"places": [("Shown", True), ("Hidden", False)]}, {"titles": ["Shown"]},
                 "게시 취소한 지점은 빠진다"),
        ]
        run_cases(self, cases, body)

    # 기능: 영업 중 · 종료 문구 (영업시간 없음) · F-LOCATIONS-002 · T-LOCATIONS-002-FUNC-002
    @feature("F-LOCATIONS-002")
    def test_no_hours_means_closed(self):
        place = fa.make_location(self.tree.locations, "No hours", week=[])
        with frozen_now(*MON, 12):
            s = h.soup(self.get(place.url))
        self.assertEqual(h.text(s.select_one(".stand-first")), CLOSED)

    # 기능: 영업시간 표 (줄 없음) · F-LOCATIONS-003 · T-LOCATIONS-003-FUNC-002
    @feature("F-LOCATIONS-003")
    def test_no_hours_hides_the_block(self):
        place = fa.make_location(self.tree.locations, "No hours", week=[])
        self.assertIsNone(h.soup(self.get(place.url)).select_one(".location-opening"))

    # 기능: 주소 · 지도 (좌표 변형) · F-LOCATIONS-004 · T-LOCATIONS-004-FUNC-002
    @feature("F-LOCATIONS-004")
    def test_coordinate_variants(self):
        self.client.raise_request_exception = False   # 서버 오류(500)를 응답으로 받는다

        def body(c):
            place = fa.make_location(self.tree.locations, "Map place", week=[])
            fa.force_lat_long(place, c.given["lat_long"])
            self.assertEqual(self.get(place.url).status_code, c.expect["status"])
            self.assertEqual(self.get("/locations/").status_code, 200)   # 목록은 영향 없음

        cases = [
            Case("no-comma", "E", {"lat_long": "abc"}, {"status": 500}, "쉼표가 없는 좌표(저장 검사를 우회한 경우)", "S-05"),
            Case("empty-longitude", "E", {"lat_long": "64.1,"}, {"status": 200}, "쉼표는 있고 뒤가 비어 있다"),
        ]
        run_cases(self, cases, body)

    # 기능: 주소 · 지도 (저장 검사) · F-LOCATIONS-004 · T-LOCATIONS-004-FUNC-003
    @feature("F-LOCATIONS-004")
    def test_save_rejects_bad_coordinates(self):
        with self.assertRaises(ValidationError) as ctx:
            fa.make_location(self.tree.locations, "Bad", lat_long="abc", week=[])
        self.assertIn("Lat Long must be a comma-separated numeric lat and long", str(ctx.exception))
