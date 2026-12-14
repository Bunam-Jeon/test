"""Factory (FA-*): 업무 도메인별 데이터 생성 (docs/TEST_STANDARD.md 4절).

규칙
- 데이터는 **이 파일의 함수로만** 만든다. 테스트 파일에서 `Model.objects.create()` · `add_child()`를 직접 부르지 않는다.
- 모든 인자에 기본값이 있다. 테스트는 **그 테스트가 보는 값만** 넘긴다(속성 재정의).
- 이름으로 찾는 값(원산지 · 빵 종류 · 재료 · 컬렉션 · 사람)은 `get_or_create`라서 같은 이름이면 다시 만들지 않는다.
- 페이지는 부모 아래에 붙여 만든다. 부모는 `build_tree()`가 돌려주는 `Tree`에서 얻는다.
- 슬러그 · 제목 · 시각은 일련번호로 서로 다르게 만든다(정렬 · 중복 문제가 우연히 생기지 않게).
"""
import contextlib
import datetime as dt
import io
import itertools
import json
from types import SimpleNamespace

from django.core.files.base import ContentFile
from django.core.management import call_command
from django.utils import timezone
from django.utils.text import slugify
from PIL import Image as PILImage

from bakerydemo.base.models import (
    FooterText, FormField, FormPage, GalleryPage, HomePage, People, StandardPage,
)
from bakerydemo.blog.models import BlogIndexPage, BlogPage, BlogPeopleRelationship
from bakerydemo.breads.models import (
    BreadIngredient, BreadPage, BreadsIndexPage, BreadType, Country,
)
from bakerydemo.locations.models import LocationOperatingHours, LocationPage, LocationsIndexPage

from .env import SITE_HOST, SITE_PORT
from .helpers.compat import Collection, Image, Page, PageViewRestriction, Site

_seq = itertools.count(1)
_BASE_TIME = dt.datetime(2020, 1, 1, 9, 0, tzinfo=dt.timezone.utc)


def _n():
    return next(_seq)


def _stamp():
    """FA-* 공통: 만들 때마다 1분씩 늦어지는 '처음 공개한 시각' (정렬 검증용)."""
    return _BASE_TIME + dt.timedelta(minutes=_n())


def _add(parent, page, show_in_menus=False):
    page.show_in_menus = show_in_menus
    if not page.slug:
        page.slug = f"{slugify(page.title) or 'page'}-{_n()}"
    parent.refresh_from_db()   # 케이스마다 DB를 되돌리므로 메모리의 자식 수가 낡을 수 있다
    return parent.add_child(instance=page)


# ---------------------------------------------------------------- 이미지 · 컬렉션 · 사람
def make_collection(name="Test collection"):
    root = Collection.get_first_root_node()
    found = root.get_children().filter(name=name).first()
    return found or root.add_child(name=name)


def make_image(title=None, collection=None, size=(600, 400)):
    title = title or f"Image {_n()}"
    buf = io.BytesIO()
    PILImage.new("RGB", size, (200, 120, 60)).save(buf, "PNG")
    img = Image(title=title, file=ContentFile(buf.getvalue(), name=f"{slugify(title)}-{_n()}.png"))
    if collection is not None:
        img.collection = collection
    img.save()
    return img


def make_person(first="Pat", last="Baker", job="Baker", image=None):
    person, _ = People.objects.get_or_create(
        first_name=first, last_name=last, defaults={"job_title": job, "image": image})
    return person


# ---------------------------------------------------------------- 본문 블록 (FA-BLOCKS)
def paragraph(html="<p>Paragraph text.</p>"):
    return {"type": "paragraph_block", "value": html}


def heading(text="Heading text", size="h3"):
    return {"type": "heading_block", "value": {"heading_text": text, "size": size}}


def quote(text="Quoted text.", who="Someone"):
    return {"type": "block_quote", "value": {"text": text, "attribute_name": who}}


def image_block(image, caption="", attribution=""):
    return {"type": "image_block", "value": {"image": image.pk, "caption": caption, "attribution": attribution}}


def embed(url):
    return {"type": "embed_block", "value": url}


def stream(*blocks):
    return json.dumps(list(blocks))


# ---------------------------------------------------------------- 사이트 뼈대 (FX-SITE · FX-TREE)
DEFAULT_HOME = dict(
    title="Welcome", hero_text="Hero text", hero_cta="Call to action",
)


def build_tree():
    """FX-TREE: 기본 사이트 + 홈 + 빵 · 지점 · 블로그 목록, 갤러리, 문의 폼, 소개 (모두 메뉴에 표시). 내용은 비어 있다."""
    Site.objects.all().delete()
    for child in Page.get_first_root_node().get_children():
        child.delete()
    root = Page.get_first_root_node()
    home = root.add_child(instance=HomePage(slug="home", **DEFAULT_HOME))
    Site.objects.create(hostname=SITE_HOST, port=SITE_PORT, root_page=home, is_default_site=True,
                        site_name="test")
    tree = SimpleNamespace(
        home=home,
        breads=_add(home, BreadsIndexPage(title="Breads", slug="breads"), True),
        locations=_add(home, LocationsIndexPage(title="Locations", slug="locations"), True),
        blog=_add(home, BlogIndexPage(title="Blog", slug="blog"), True),
        gallery=_add(home, GalleryPage(title="Gallery", slug="gallery"), True),
        form=_add(home, FormPage(title="Contact Us", slug="contact-us",
                                 body=stream()), True),
        about=_add(home, StandardPage(title="About", slug="about"), True),
    )
    return tree


def update_page(page, **fields):
    """이미 있는 페이지의 값을 바꿔 저장한다(저장 전에 다시 읽어 낡은 값으로 덮어쓰지 않는다)."""
    page.refresh_from_db()
    for key, value in fields.items():
        setattr(page, key, value)
    page.save()
    return page


def configure_home(home, **fields):
    return update_page(home, **fields)


def make_standard(parent, title=None, body=None, image=None, introduction="", show_in_menus=False):
    title = title or f"Standard {_n()}"
    page = StandardPage(title=title, body=body if body is not None else stream(), image=image,
                        introduction=introduction)
    return _add(parent, page, show_in_menus)


def configure_gallery(gallery, collection=None, introduction="", image=None):
    return update_page(gallery, collection=collection, introduction=introduction, image=image)


def make_footer(body="<p>Footer text</p>"):
    return FooterText.objects.create(body=body)


# ---------------------------------------------------------------- 빵 (FA-BREAD)
def make_country(name):
    return Country.objects.get_or_create(title=name)[0]


def make_bread_type(name):
    return BreadType.objects.get_or_create(title=name)[0]


def make_ingredient(name):
    return BreadIngredient.objects.get_or_create(name=name)[0]


def make_bread(parent, title=None, origin=None, bread_type=None, ingredients=(), image=None,
               introduction="", body=None, live=True, first_published_at=None, show_in_menus=False):
    title = title or f"Bread {_n()}"
    page = BreadPage(
        title=title, introduction=introduction, image=image, live=live,
        first_published_at=first_published_at or _stamp(),
        origin=make_country(origin) if origin else None,
        bread_type=make_bread_type(bread_type) if bread_type else None,
        body=body if body is not None else stream(),
    )
    page = _add(parent, page, show_in_menus)
    if ingredients:
        page.ingredients.set([make_ingredient(i) for i in ingredients])
        page.save()
    return page


# ---------------------------------------------------------------- 블로그 (FA-BLOG)
def make_blog(parent, title=None, introduction="Intro text.", date_published=None, authors=None,
              tags=(), image=None, body=None, subtitle="", live=True):
    title = title or f"Post {_n()}"
    page = BlogPage(
        title=title, introduction=introduction, image=image, subtitle=subtitle, live=live,
        date_published=date_published, first_published_at=_stamp(),
        body=body if body is not None else stream(),
    )
    page = _add(parent, page)
    for person in (authors if authors is not None else [make_person()]):
        BlogPeopleRelationship.objects.create(page=page, people=person)
    if tags:
        page.tags.add(*tags)
        page.save()
    return page


# ---------------------------------------------------------------- 지점 (FA-LOCATION · FA-HOURS)
T = dt.time
# 요일 코드는 저장값 그대로다(화 = TUES, 목 = THUR). 영업 판정은 이 값과 `strftime('%a')`를 비교한다(S-01).
DEFAULT_WEEK = [
    ("MON", T(9), T(18)), ("TUES", T(9), T(20)), ("WED", T(6), T(18)), ("THUR", T(9), T(22)),
    ("FRI", T(9), T(18)), ("SAT", T(9), T(13)), ("SUN", None, None),
]


def make_hours(location, day, opening, closing):
    """여는 시각이 None이면 휴무 줄."""
    return LocationOperatingHours.objects.create(
        location=location, day=day, opening_time=opening, closing_time=closing,
        closed=opening is None, sort_order=_n())


def make_location(parent, title=None, address="1 Test Street", lat_long="64.1,-21.9", introduction="",
                  image=None, week=DEFAULT_WEEK, live=True):
    title = title or f"Location {_n()}"
    page = _add(parent, LocationPage(
        title=title, address=address, lat_long=lat_long, introduction=introduction, image=image,
        live=live, body=stream()))
    for day, opening, closing in week:
        make_hours(page, day, opening, closing)
    return page


# ---------------------------------------------------------------- 문의 폼 (FA-FORMPAGE)
DEFAULT_FORM_FIELDS = [
    dict(label="Subject", field_type="singleline", required=True),
    dict(label="Your Name", field_type="singleline", required=True),
    dict(label="Your Email", field_type="email", required=True, default_value="you@example.com"),
    dict(label="Purpose", field_type="dropdown", required=True, choices="Comment, Question, Feedback"),
    dict(label="Body", field_type="multiline", required=True),
]
VALID_FORM_POST = {
    "subject": "Hi", "your_name": "Kim", "your_email": "kim@example.com",
    "purpose": "Question", "body": "Hello there",
}


def configure_form(form, fields=DEFAULT_FORM_FIELDS, to_address="us@example.com",
                   from_address="you@example.com", subject="Contact message",
                   thank_you_text="<p>Thanks! We have your message.</p>"):
    FormField.objects.filter(page_id=form.pk).delete()
    for order, spec in enumerate(fields):
        FormField.objects.create(page=form, sort_order=order, **spec)
    return update_page(form, to_address=to_address, from_address=from_address, subject=subject,
                       thank_you_text=thank_you_text)


# ---------------------------------------------------------------- 페이지 상태 (FA-STATE)
def unpublish(page):
    page.unpublish()
    return page


def schedule_go_live(page, when):
    Page.objects.filter(pk=page.pk).update(go_live_at=when, live=False)


def set_expiry(page, when):
    Page.objects.filter(pk=page.pk).update(expire_at=when)


def restrict_with_password(page, password="secret"):
    return PageViewRestriction.objects.create(page=page, restriction_type="password", password=password)


def set_menu(page, flag):
    return update_page(page, show_in_menus=flag)


def make_collection_images(collection, count, prefix="Pic"):
    return [make_image(f"{prefix} {i}", collection=collection) for i in range(1, count + 1)]


def reindex():
    """검색 색인을 다시 만든다. 검색 테스트는 데이터를 만든 뒤 이것을 부른다(색인 갱신 시점에 기대지 않는다)."""
    with contextlib.redirect_stdout(io.StringIO()):
        call_command("update_index", verbosity=0)


def force_lat_long(location, value):
    """저장 검사를 우회해 좌표 값을 바꾼다(검사가 막는 값이 화면에서 어떻게 되는지 볼 때만 쓴다, S-05)."""
    LocationPage.objects.filter(pk=location.pk).update(lat_long=value)
