"""화면(HTML) 읽기 도우미. 사용자가 보는 글자 · 링크 · 개수만 꺼낸다 (구현 세부는 읽지 않는다)."""
import re

from bs4 import BeautifulSoup


def soup(response):
    return BeautifulSoup(response.content.decode("utf-8"), "html.parser")


def text(el):
    """요소의 보이는 글자(공백을 하나로 줄임). 요소가 없으면 None."""
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el is not None else None


def texts(els):
    return [text(e) for e in els]


def menu_items(s):
    """상단 메뉴: [(글자, 주소, 드롭다운 여부, [하위 글자])]"""
    out = []
    for li in s.select("#main-navigation > ul > li"):
        out.append((
            text(li.a),
            li.a["href"],
            "has-submenu" in li.get("class", []),
            texts(li.select("ul.dropdown-menu a")),
        ))
    return out


def breadcrumb(s):
    return texts(s.select(".breadcrumb li"))


def hero(s):
    h = s.select_one(".home-hero")
    return {
        "h1": text(h.h1),
        "lead": text(h.select_one(".lead")),
        "links": [(text(a), a["href"]) for a in h.select("a")],
        "text": text(h),
    }


def featured(s, n):
    """홈 추천 섹션 n의 (제목, [항목 제목])"""
    sec = s.select_one(f".feature-{n}")
    return text(sec.h2), [text(li.find("h3")) for li in sec.select("li")]


def title_tag(s):
    return text(s.title)


def meta_description(s):
    m = s.find("meta", {"name": "description"})
    return m.get("content") if m else None


def pagination_hrefs(s):
    return [a.get("href") for a in s.select(".pagination a")]


def words(string):
    return len(string.split())
