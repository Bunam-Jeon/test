"""여러 기능에 걸친 값 모음 (연계 · 정합성 확인용). 화면 · API · 사이트맵에서 보이는 숫자만 읽는다."""
from . import html as h


def sitemap_count(tc):
    return tc.get("/sitemap.xml").content.decode().count("<url>")


def api_total(tc, path="/api/v2/pages/"):
    return tc.get(path).json()["meta"]["total_count"]


def visibility(tc, *, post, tag, word):
    """한 블로그 글이 노출되는 모든 자리의 값 (F-HOME-013 · C-01).

    post: 확인할 글 페이지, tag: 그 글에 붙은 태그 슬러그, word: 그 글의 제목에만 든 검색어.
    """
    blog_url = post.get_parent().url
    return {
        "blog_list": len(h.soup(tc.get(blog_url)).select(".blog-list-item")),
        "detail_status": tc.get(post.url).status_code,
        "tag_list": len(h.soup(tc.get(f"{blog_url}tags/{tag}/")).select(".blog-list-item")),
        "home_section3": len(h.soup(tc.get("/")).select(".feature-3 li")),
        "search": len(h.soup(tc.get("/search/", {"q": word})).select("main li")),
        "api_total": api_total(tc),
        "api_detail_status": tc.get(f"/api/v2/pages/{post.pk}/").status_code,
        "sitemap": sitemap_count(tc),
    }
