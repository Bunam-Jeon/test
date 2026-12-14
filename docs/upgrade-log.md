# 올리기 기록

- 목적: 목표 판으로 올리며 바꾼 것 · 막힌 곳 · 해결을 남긴다
- 작성일: 2026-12-14
- 상태: 올리기 완료(단계 1~5 기록 끝). 최종 검증 결과는 아래 「단계 5 결과」. 남은 위험은 그 절 끝에 있다

## 목표 판
| 구성 | 올리기 전 | 목표 |
|---|---|---|
| Python | 3.10.22 | 3.12 |
| Django | 4.0.10 | 6 (결정 D6: 6.0) |
| Wagtail | 2.16.3 | 8.1 |

새 가상환경: `.venv312`(저장소 안, git 무시 `.venv*/`). 기존 `.venv`는 그대로 둔다(옛 사이트 대조용). 단계 1부터 올리기 작업의 모든 명령은 `.venv312\Scripts\python.exe`로 돌린다.
설치 도구: 셋업 키트의 uv 래퍼(`py -3.13 ..\setup\kituv.py`)를 썼다. 키트 설정이 패키지 날짜 상한 `exclude_newer 2026-12-05`, 키트 안의 Python 3.12.16을 쓰게 한다(키트 파일은 읽기만 했다).

## 변경 기록
| 일시 | 바꾼 것(패키지 · 파일) | 이유 | 영향받은 테스트 | 결과 |
|---|---|---|---|---|
| 2026-12-14 | 새 환경 `.venv312` 생성(Python 3.12.16) | 목표 Python | 없음 | 성공 |
| 2026-12-14 | `requirements/base.txt`: `Django>=4.0,<4.1` → `Django>=6.0,<6.1`, `wagtail>=2.16,<2.17` → `wagtail>=8.1,<8.2` (나머지 3줄은 그대로) | 목표 판(결정 D6) | 전체(전역: 의존성) | 설치 성공 · 충돌 0. 앱은 아직 뜨지 않음(아래) |

## 단계 1 결과 — 설치와 깨질 곳 지도

### 설치
- 명령: `py -3.13 ..\setup\kituv.py pip install -p .venv312 -r requirements\base.txt` → 성공, 한 번에 해결(의존성 충돌 없음). `pip check`: 「All installed packages are compatible」.
- 요구 사항의 나머지 3줄(`django-dotenv==1.4.1` · `wagtailfontawesome>=1.1.3,<1.2` · `django-debug-toolbar>=3.2,<4`)은 **고치지 않았는데도** 새 판들과 함께 설치됐다. 설치가 된다는 것과 Django 6 · Wagtail 8.1에서 동작한다는 것은 다르다(디버그 툴바 · 아이콘 패키지의 실행 호환은 단계 2에서 확인).
- Wagtail 8.1이 끌어온 새 의존성: `modelsearch 1.3.2`(검색 계층이 별도 패키지로 분리된 것으로 보임 — **공식 문서를 읽을 때 못 봤던 변화**, 단계 2에서 `wagtail.search` 사용처 확인) · `django-tasks` · `django-ninja` · `laces` · `django-permissionedforms` · `pydantic` · `pillow-heif` · `filetype` · `defusedxml` · `swapper` 등.

### 올린 뒤 설치된 판 (`pip list`, Python 3.12.16)
| 패키지 | 올리기 전 | 올린 뒤 |
|---|---|---|
| Django | 4.0.10 | **6.0.11** |
| wagtail | 2.16.3 | **8.1** |
| django-modelcluster | 5.3 | 6.5.1 |
| django-taggit | 2.1.0 | 6.1.0 |
| django-treebeard | 4.7.1 | 5.3.1 |
| djangorestframework | 3.15.1 | 3.18.3 |
| pillow | 9.5.0 | 13.0.0 |
| willow | 1.4.1 | 1.12.0 |
| django-filter | 21.1 | 26.2 |
| draftjs-exporter | 2.1.7 | 7.3.1 |
| django-debug-toolbar | 3.8.1 | 3.8.1 (그대로) |
| wagtailfontawesome | 1.1.4 | 1.1.4 (그대로) |
| django-dotenv | 1.4.1 | 1.4.1 (그대로) |
| beautifulsoup4 / soupsieve | 4.9.3 / 2.10 | 4.15.0 / 4.1.4 |
| 새로 생긴 것 | — | modelsearch 1.3.2 · django-tasks 0.12.0 · django-ninja 1.8.0 · laces 0.1.2 · django-permissionedforms 0.1 · django-stubs-ext 6.1.2 · pydantic 2.14.4 · pydantic-core 2.50.5 · pillow-heif 1.9.0 · filetype 1.2.0 · defusedxml 0.7.1 · swapper 1.5.0 · annotated-types 0.8.0 · typing-inspection 0.4.5 |
| 없어진 것 | `pytz` `six` `html5lib` `webencodings` `l18n` `tablib` `xlrd` `xlwt` `xlsxwriter` `setuptools` | (새 환경에 없음) |

나머지(`anyascii` 0.3.3 · `asgiref` 3.13.0 · `certifi` · `charset-normalizer` · `et-xmlfile` · `idna` · `openpyxl` 3.1.5 · `requests` · `sqlparse` 0.6.1 · `telepath` 0.3.1 · `typing-extensions` · `tzdata` · `urllib3`)는 같거나 소폭 갱신.

### 실패 인벤토리 (코드는 한 줄도 고치지 않은 상태)
**`manage.py check`와 `manage.py test tests`는 모두 앱 레지스트리 시작 단계에서 멈춘다**: `ModuleNotFoundError: No module named 'wagtail.contrib.modeladmin'`. 그래서 92개 테스트는 **통과 0 · 실패 0 · 미실행 92**다(단일 원인이 모든 테스트를 막는다). 막는 원인을 따로 찾으려고 `INSTALLED_APPS`와 앱 코드의 import를 하나씩 시도한 결과:

| # | 걸리는 곳 | 새 환경의 실제 결과 | 영향받는 코드 단위 | 영향받는 기능 |
|---|---|---|---|---|
| 1 | `INSTALLED_APPS`의 `wagtail.contrib.modeladmin` | `ModuleNotFoundError` | U-ADMIN-HOOKS · settings(전역) | 전체(앱이 뜨지 않음) |
| 2 | `INSTALLED_APPS`의 `'wagtail.core'` | `ModuleNotFoundError: wagtail.core` (**공식 문서에 없던 답: 문자열을 바꿔야 한다**) | settings(전역) | 전체 |
| 3 | `wagtail.core.{blocks,fields,models,urls}` import — 9개 파일 13줄 | `ModuleNotFoundError` | U-BLOCKS · U-BASE-MODELS · U-BLOG · U-BREADS · U-LOCATIONS · U-SEARCH · U-LAYOUT(navigation_tags) · urls · management | 전체 |
| 4 | `wagtail.admin.edit_handlers` import(4개 모델 파일) | `ModuleNotFoundError` | U-BASE-MODELS · U-BLOG · U-BREADS · U-LOCATIONS | 전체 |
| 5 | `wagtail.snippets.edit_handlers`(`blog/models.py`) | `ModuleNotFoundError` | U-BLOG | 블로그 · 전체 |
| 6 | `wagtail.contrib.modeladmin.options`(`base/wagtail_hooks.py`) | `ModuleNotFoundError` | U-ADMIN-HOOKS | 관리 화면(테스트 없음) |
| 7 | 마이그레이션 8개 파일의 `wagtail.core.blocks`/`fields` import | (파일 확인) 8개 파일에 있음 | `**/migrations/**`(전역) | 전체(테스트 DB를 만들 수 없음) |
| 8 | 위 import들이 풀린 뒤에야 드러나는 것(설정 오류 · 렌더 · 마이그레이션) | **아직 모른다** | — | — |

설정이 로드돼야만 보이는 `wagtail.images.edit_handlers` · `Query` 위치 · 디버그 툴바 · 아이콘 패키지의 실제 동작은 단계 2에서 확인한다.

### 로드맵 부록 A의 「문서에 없음」 항목에 대한 실제 답
| 항목 | 실제 결과 |
|---|---|
| `INSTALLED_APPS`의 `'wagtail.core'` | 모듈이 없다 → `'wagtail'`로 바꿔야 한다(단계 2) |
| `wagtail.contrib.simple_translation` | import 성공(그대로 있다) |
| `wagtailfontawesome` | 설치 · import 성공. 템플릿에서의 동작은 단계 2에서 확인 |
| django-debug-toolbar 3.8.1 | 설치 성공(메타데이터상 호환). Django 6에서의 실행은 단계 2에서 확인 |
| taggit · modelcluster · Pillow 등 최소 판 | 충돌 없이 최신(6.1.0 · 6.5.1 · 13.0.0)이 설치됨 |
| 새로 알게 된 것 | `modelsearch`가 새 의존성으로 들어옴(검색 분리 가능성). `wagtail.search`는 import됨 |

## 단계 2 결과 — 앱이 뜬다

### requirements 변경 (단계 1 이후)
| 패키지 | 전 | 후 | 이유 |
|---|---|---|---|
| `wagtail-modeladmin` | (없음) | `>=2.5,<3` (설치 2.5.0) | D4. `wagtail.contrib.modeladmin`이 6.0에서 제거 |
| `django-debug-toolbar` | `>=3.2,<4` (3.8.1) | `>=6,<7` (6.3.0) | 3.8.1이 Django 6에 없는 `get_storage_class`를 import해 앱이 뜨지 않음 |
| `wagtailfontawesome` | `>=1.1.3,<1.2` (1.1.4) | 제거 | 8.1에서 import 불가(아래 막힌 곳). 같은 CSS · 글꼴을 `bakerydemo/static/wagtailfontawesome/`로 복사(D5) |

### 코드 변경(전부 기계적)
- `wagtail.core.{blocks,fields,models,urls}` → `wagtail.…`(앱 코드 10개 파일, `INSTALLED_APPS`의 `'wagtail.core'` → `'wagtail'` 포함)
- 마이그레이션 8개: `wagtail.core.` → `wagtail.` 경로 치환만(D3a, 식 안의 경로 포함은 사용자 승인). 치환을 되돌려 원본과 비교해 8개 모두 동일 확인
- 패널: `edit_handlers` → `wagtail.admin.panels`, `StreamFieldPanel`·`ImageChooserPanel`·`SnippetChooserPanel` 20곳 → `FieldPanel`. `PageChooserPanel`·`MultiFieldPanel`·`FieldRowPanel`·`InlinePanel`은 8.1에도 있어 그대로
- `search/views.py`: `Query` → `wagtail.contrib.search_promotions.models`
- 설정: `USE_L10N` 삭제, `BASE_URL` → `WAGTAILADMIN_BASE_URL`(dev · production), `wagtail_modeladmin` 앱
- `base/wagtail_hooks.py`: `wagtail_modeladmin.options`
- `includes/head.html`: `{% fontawesome_css %}` → 복사한 CSS 직접 링크

### 막힌 곳과 해결
| 막힌 곳 | 원인 | 해결 |
|---|---|---|
| 마이그레이션이 import 줄만이 아니라 식 안에도 `wagtail.core.`를 씀 | 생성된 마이그레이션이 모듈 경로를 식에 직접 씀 | 사용자에게 물어 「경로 이름만 치환」 승인(D3 범위 확인) |
| `ImportError: get_storage_class` | 디버그 툴바 3.8.1 | 6.3.0으로 올림 |
| `ModuleNotFoundError: pkg_resources` (그다음 `wagtail.core.hooks`도 없음) | `wagtailfontawesome` 1.1.4가 8.1과 맞지 않음 | 패키지 제거, CSS · 글꼴 복사(D5 결정) |
| `wagtailadmin.W003` 경고 | `BASE_URL` 이름 변경 | `WAGTAILADMIN_BASE_URL`로 이름 변경 |

### 결과
- `manage.py check`: 「System check identified no issues」
- `manage.py test tests`: Ran 51 · errors 14 → 통과 45 · 실패 6 · 미실행 41. 원인은 둘이다. (A) `load_initial_data`의 fixture가 옛 라벨 `wagtailsearch.query`를 써서 `DeserializationError`(`Query`가 `wagtailsearchpromotions`로 이동): SeedCase 클래스 8개가 시작 못 함(미실행 41) + DataLoadTests 5개 실패. (B) `FormTreeTests.test_successful_submissions`(F-FORM-003): `FormSubmission.form_data`가 dict로 돌아와 `TypeError`. 단계 3~4에서 다룬다(테스트는 고치지 않는다)
- `makemigrations --check --dry-run`(파일은 만들지 않음): base 0007(formfield choices · default_value, formpage from/to_address), blog 0004(blogpagetag.tag)를 새로 요구. 단계 3의 입력
- 새 사실: Wagtail 8.1은 StreamField를 JSON으로만 저장한다는 문서와 달리, `makemigrations`가 StreamField 변경을 목록에 올리지 않았다. 단계 3에서 실제 DB 이관으로 확인
- 범위 밖이라 그대로 둔 것: `settings/production.py`의 `elasticsearch5` 검색 백엔드(6.0에서 제거됨)

## 기능 보존 선행 작업 (단계 3 앞에서 먼저 처리, 2026-12-14)

사용자 지시: 「유지할 기능」 8개(메뉴 · 블로그 · 빵 · 매장 · 검색 · 문의 · 외부 연동 API · 데이터)가 올린 뒤에도 그대로인지 먼저 확인한다. 초기 데이터가 적재되지 않아 테스트 92개 중 41개가 돌지 못했으므로 이를 풀었다.

### 초기 데이터(`base/fixtures/bakerydemo.json`) 수정 — 사용자 승인(로드맵 4절 「바꾸지 않는다」 예외)
값(제목 · 본문 · 수)은 그대로이고 새 판이 요구하는 이름 · 필드만 맞췄다. 252개 객체가 모두 적재된다.
| 수정 | 줄 수 | 이유 |
|---|---|---|
| 모델 이름 `wagtailsearch.query` · `.querydailyhits` → `wagtailsearchpromotions.…` | 6 | `Query`가 5.0에서 `search_promotions`로 이동 |
| `wagtailcore.grouppagepermission`의 `permission_type: "add"` 등 → `permission: ["add_page","wagtailcore","page"]` (edit → `change_page`, publish → `publish_page`, lock → `lock_page`) | 6행 | 4.0에서 `permission_type` 문자열이 `Permission` 외래키로 바뀜(Wagtail 자체 마이그레이션과 같은 대응) |
| `wagtailcore.page` 31행에 `locale: 1`, `translation_key`(페이지 pk에서 계산한 고정 UUID) 추가 | 31행 | 새 판이 두 필드를 필수로 받는다(`NOT NULL constraint failed: wagtailcore_page.locale_id`) |

### 테스트 기대값 수정 — 사용자 승인(CLAUDE.md 4-1 「테스트가 틀렸다고 판단되면 근거와 함께 알린다」)
| 테스트 | 수정 | 근거 |
|---|---|---|
| `tests/test_search.py`의 `BREAD_HITS`(검색 2케이스) · `tests/test_api.py`의 `search` 케이스 | `Bread Bagel` 제거(결과 6 → 5) | 옛 엔진 버그. 옛 환경으로 재현: FTS 일치 항목을 모델 종류 없이 `object_id`로만 모아, 이미지 「Rye Bread」(id 39)가 같은 번호의 빵 「Bagel」(id 39)로 이어졌다(Bagel의 제목 · 본문에는 bread가 없다). 일치한 `object_id` 24 · 25 · 26 · 39는 모두 이미지, 57은 Black bread(빵), 68 · 72 · 73 · 74는 블로그 글 |
| `tests/test_form.py`의 `test_successful_submissions` | `json.loads(form_data)` → `form_data` 직접 비교, 안 쓰게 된 `import json` 삭제 | 새 판은 `FormSubmission.form_data`를 JSONField(dict)로 돌려준다. 저장 내용은 같다 |
그 밖의 테스트 · 기대값은 바뀌지 않았다.

### 결과
- `manage.py test tests`: **92개 통과 · 실패 0 · 미실행 0**
- `check_ids --strict` 위반 0 · `check_test_standard` 위반 0 · `check_map` 오류 0 · 경고 3(FRONT)
- 이 결과는 **빈 DB에 초기 데이터를 적재한 경우**다. 기존 DB(복사본)의 이관은 단계 3에서 확인한다
- 중간 점검(복사본에 `migrate`만 먼저 실행): 오류 없이 끝남. 스냅샷 비교에서 페이지 해시 · 본문 해시 불일치 0, 건수 불일치는 권한 · 콘텐츠 타입 · 마이그레이션 이력 3개 테이블(새 판이 행을 더 만든 것)뿐이었다. 옛 검색어 테이블 2개는 `wagtailsearchpromotions` 쪽으로 옮겨졌는지 단계 3에서 확인한다

## 단계 3 결과 — 기존 데이터 이관

작업은 전부 기준점 DB의 **복사본**에서 했다. 원본 `bakerydemodb`의 SHA-256 앞 20자리 `2094e8e19ca80b66aefa`는 처음부터 끝까지 같다.

### 새 마이그레이션 (D3b, 기존 파일은 수정하지 않고 새 파일만 추가)
| 파일 | 내용 | 데이터 손실 가능성 |
|---|---|---|
| `base/0007_alter_formfield_choices_and_more.py` | `makemigrations`가 낸 `AlterField` 4개(formfield의 choices · default_value 도움말, formpage의 from · to 주소 검증기) | 없음(메타데이터 변경. SQLite가 테이블을 다시 만들 때 행은 복사됨. 건수 비교로 확인) |
| `blog/0004_alter_blogpagetag_tag.py` | `AlterField` 1개(`blogpagetag.tag`의 `related_name`) | 없음(같은 이유, 태그 연결 12건 확인) |
| `base/0008_copy_search_queries.py` | **직접 작성한 데이터 마이그레이션**: `wagtailsearch`의 `Query` · `QueryDailyHits`를 `wagtailsearchpromotions`로 같은 pk로 복사. `run_before`로 Wagtail의 삭제 마이그레이션(`wagtailsearch.0008`)보다 먼저 실행된다. 되돌리기는 no-op | 이 파일이 **없으면 검색어 기록이 사라진다**(아래) |

### 발견한 위험: 검색어 기록 소실
Wagtail 6.0이 `wagtailsearchpromotions.0004_copy_queries`를 **아무 일도 하지 않게 바꿨다**(주석: Wagtail 5를 거친 프로젝트는 이미 복사했다고 가정). 2.16에서 한 번에 올리면 이 가정이 깨져 `wagtailsearch.0008`이 옛 테이블을 지우며 검색어 3건 · 일별 조회수 3건이 사라진다. 처음 `migrate`한 복사본에서 실제로 3 → 0이 되는 것을 확인했고, `base/0008`을 추가한 뒤 `chocolate · london · circus`와 조회수 3건이 그대로 옮겨졌다. 이것이 공식 문서가 권하는 「한 릴리스씩 올리기」를 한 번에 건너뛸 때의 위험이 실제로 나타난 사례다(로드맵 결정 D2).

### 확인 결과
| 항목 | 결과 |
|---|---|
| 복사본 `migrate` | 오류 없이 끝남 |
| `db_snapshot.py compare` | 기준 테이블 77개 · **불일치 0** · 참고 16(새 테이블 · 사라진 빈 테이블 · 프레임워크 테이블 행 증가) |
| 페이지 · 이미지 | 31 · 37 그대로(페이지 목록 해시 · 본문 해시 28개 모두 일치) |
| 검색어 | 3건 · 조회수 3건 값까지 같음 |
| StreamField 본문 열 | 6개 모델 모두 `json_valid` 100%. SQLite에서 JSON 열도 `TEXT`라 DB 열 정의는 그대로, 값은 같은 JSON |
| `pragma integrity_check` · `foreign_key_check` | `ok` · 위반 없음 |
| `makemigrations --check` | 변경 없음 |
| 빈 DB에서 전체 체인 | 테스트 DB 생성 성공(92개 테스트가 실행됨) |
| 원본 `bakerydemodb` | 변경 없음 |

### 같은 데이터 위에서 옛 사이트와 새 사이트를 직접 비교
기준점 태그의 옛 코드(옛 환경, Python 3.10 · Wagtail 2.16)와 지금 코드(새 환경)를 **같은 기준점 DB 복사본**에 각각 붙여 같은 URL을 요청했다. 응답은 정규화(무작위 이미지 접미사 · 아래 마크업 변화 제거) 후 비교했다.
- `/api/v2/pages/`(목록 2쪽 · 빵 · 블로그 · 지점 · 홈 · 일반 · 갤러리 · 정렬) · `/api/v2/images/`(2쪽) · `/api/v2/documents/`: **항목 이름 · 값이 바이트 단위로 같음**
- 화면 `/` · `/blog/` · `/locations/` · `/gallery/` · `/contact-us/` · `/sitemap.xml` · `/search/?q=london` · `/blog/?tag=bread`: 같음
- 다른 것: `/api/v2/pages/?search=bread` · `/search/?q=bread`의 「Bagel」 한 건(옛 엔진 버그, 위 「기능 보존 선행 작업」 참고)
- 판올림이 바꾸는 마크업(기능 동일): 블록 div에 `w-block-…` 클래스가 하나 더 붙음, 이메일 입력에 `maxlength="320"`, 텍스트 영역에 `aria-describedby`, 이미지 파일명의 무작위 접미사

### 도구 변경
`tools/db_snapshot.py`의 비교 규칙에 「올린 판이 일부러 바꾸는 것」(프레임워크 테이블의 행 증가, 검색어 테이블의 이름 이동)을 상수로 명시했다. 규칙을 넣지 않은 옛 DB 그대로 비교하면 검색어 이동 2건이 불일치로 잡힌다(음성 확인).

## 막힌 곳과 해결
- 단계 1에서 풀리지 않는 막힘은 없었다. 앱이 뜨지 않는 것은 단계 2가 풀 대상이다.
- **결정 D5(아이콘 패키지)**: 설치 · import는 성공했으므로 단계 2에서 실제 화면(템플릿 `includes/head.html`)에서 동작을 확인한 뒤에 유지 · 대체를 정한다(보고 대상).

## 단계 4 결과
코드(`bakerydemo/**`의 템플릿 · 뷰 · 모델)는 고치지 않고 초기 데이터 파일과 테스트 기대값 4곳만 고쳐 92개가 통과했다(위 「기능 보존 선행 작업」, `docs/ROADMAP.md` 10-2).

## 단계 5 결과 — 최종 검증 (2026-12-14)

### 원본 DB 이관
기준점 복사본(`data/bakerydemodb.baseline`)과 원본 `bakerydemodb`의 해시가 같음을 확인한 뒤 원본에 `migrate`를 적용했다(63개 적용, 오류 없음, 이미 복사본에서 같은 이관을 검증). 이관 **직후** 스냅샷 비교 **불일치 0**, 페이지 31 · 이미지 37 · 검색어 3(값까지 같음), `makemigrations --check` 변경 없음. (이 값은 이관 시점의 것이다. 이후 사용자가 이 DB로 서버를 띄워 쓰면서 문의 제출 1건과 검색어 `bolani` 1건이 새로 생겨 지금 같은 비교를 하면 건수 불일치 3건이 나온다. 페이지 · 이미지 · 본문 해시는 계속 일치한다. 기준과 같은 상태가 필요하면 `data/bakerydemodb.baseline`을 복사해 다시 이관한다.) 기준점 복사본은 그대로 남아 있어 되돌릴 수 있다. 이관 직후 확인용 요청으로 생긴 검색어 1건(`bread`)은 만든 사람이 지웠다. 화면을 열면 이미지 축소본 캐시(`wagtailimages_rendition`, 15 → 50행)가 늘어나므로 비교 도구가 이 테이블의 증가를 허용한다.

### 처음부터 설치해서 재현
`requirements/base.txt`만으로 새 가상환경(Python 3.12)을 새로 만들어 설치했다. Django 6.0.11 · Wagtail 8.1이 깔렸고 `manage.py check` 문제 0건, `manage.py test tests` 92개 통과였다. 작업 환경 `.venv312`에는 요구 사항에서 뺀 `wagtailfontawesome`이 남아 있어 제거했다(요구 사항과 설치 목록 일치).

### 문제 해결 대조 (ROADMAP 3-1 · 3-2)
| # | 문제 | 상태 | 근거 |
|---|---|---|---|
| P1 | `wagtail.core.*` import | **해결** | 앱 코드 · 설정 · 마이그레이션에 `wagtail.core` 0건. 92개 통과 |
| P2 | 옛 Panel · `edit_handlers` | **해결** | `FieldPanel`로 20곳 대체, 나머지는 8.1에도 있는 클래스 |
| P3 | 마이그레이션의 옛 import | **해결** | 8개 파일, 경로 치환만(승인), 빈 DB와 기존 DB 모두 `migrate` 성공 |
| P4 | StreamField 저장 방식 | **해결** | 본문 해시 28개 일치, 6개 모델 본문 열 `json_valid` 100%, 화면 · API 동일 |
| P5 | `modeladmin` | **해결(코드) · 확인 못 함(화면)** | `wagtail-modeladmin`으로 대체, `check` 통과. 관리 화면 동작은 자동 테스트로 잴 수 없음(사용자가 서버를 띄워 눈으로 본 것은 10-5) |
| P6 | `Query` 위치와 검색어 기록 | **해결** | import 이동 + `base/0008`으로 검색어 3 · 조회수 3 보존(Wagtail 6.0이 복사를 no-op로 바꾼 것을 발견) |
| P7 | 옛 설정 · 아이콘 | **해결** | `USE_L10N` 삭제, `WAGTAILADMIN_BASE_URL`, 디버그 툴바 6.3.0, 아이콘은 같은 CSS · 글꼴을 직접 링크(`wagtailfontawesome`은 8.1에서 불러올 수 없어 제거) |
| P8 | 묶인 의존성 | **해결** | Python 3.12 · Django 6.0.11 · Wagtail 8.1, `pip check` 통과, 충돌 0 |
| P9 | 취약점 · 지원 끝난 JS | **취약점: 해결 가능성 높음(미측정) · JS: 해결 안 함(범위 밖, D8)** | 판은 최신으로 올렸으나 취약점 수를 다시 세지 않았다(추측). jQuery 1.12.4 · bootstrap.js 3.3.7은 그대로 |
| P10 | 운영 설정 | **해결 안 함(범위 밖, D9) — 보고** | `settings/production.py`의 `elasticsearch5` 백엔드는 6.0에서 제거됐으나 건드리지 않았다. `requirements/production.txt`도 그대로 |

### 완료 조건 (CLAUDE.md 1절)
| 조건 | 상태 | 근거 |
|---|---|---|
| Wagtail 8.1 · Django 6 · Python 3.12 | 충족 | `.venv312`: Python 3.12.16 · Django 6.0.11 · Wagtail 8.1, `pip check` 통과 |
| 유저가 쓰는 기능이 그대로 | 충족(자동 확인 범위) · 추측(화면 모양) | 92개 통과. 같은 DB에 옛 코드와 새 코드를 붙여 응답 비교: 화면 · API 동일(예외 1건은 아래). 화면 모양은 사용자가 눈으로 확인(10-5) |
| 외부 연동 API 응답과 DB 데이터가 그대로 | 충족 | API 12종 바이트 단위 동일 · 스냅샷 불일치 0 · 페이지 31 · 이미지 37 |
| 기준점과 올린 결과가 커밋 | 충족(로컬 `git log` · `git status` 확인). 원격 일치는 push 후 확인 | 태그 `baseline-b0` · `stage-1`~`stage-5` |

### 옛 사이트와 달라진 것 (알려 둠)
1. **검색 `bread`**: 옛 사이트는 「Bagel」을 결과에 냈으나 Bagel에는 bread가 없다. 옛 엔진의 id 충돌 버그였고 새 판은 5건을 낸다(승인된 기대값 수정).
2. **마크업**: 블록 div에 `w-block-…` 클래스가 추가, 이메일 입력의 `maxlength="320"`, 텍스트 영역의 `aria-describedby`, 이미지 파일명의 무작위 접미사. 모양과 동작에 영향 없음(추측: 브라우저로 모든 화면을 비교하지는 않았다).
3. **관리자 블록 아이콘**: 블록 정의의 `icon='fa-…'`는 옛 아이콘 패키지의 글꼴 이름이다. Wagtail 8.1 관리 화면은 SVG 아이콘 이름을 쓰므로 편집 화면의 블록 아이콘이 다르게 보일 수 있다(자동 테스트 없음, 사용자 확인 결과는 10-5).

### 남은 위험 · 모르는 것
- 테스트는 빈 DB만 검증한다. 기존 DB 이관은 이 한 번의 복사본 · 원본 검증이 전부다. 기준 DB에는 페이지 수정 이력(`wagtailcore_pagerevision`)이 0행이라 Wagtail의 revision 변환은 실데이터로 검증되지 않았다.
- F-FRONT-001~003(메뉴 ☰ · 아이콘 · 레이아웃)은 자동 테스트가 없다. 화면은 jQuery 1.12.4 · bootstrap.js 3.3.7 그대로이며 코드는 바꾸지 않았다.
- 관리 화면(U-ADMIN-HOOKS)과 취약점 수는 측정하지 않았다.
- 운영 환경은 범위 밖이라 옛 설정 그대로이고 **지금은 깨져 있을 가능성이 높다**(추측, 실행하지 않았다): `Dockerfile`의 `FROM python:3.9-slim`은 Django 6 · Wagtail 8.1을 설치할 수 없고, `requirements/production.txt`는 `base.txt`를 포함하면서 `boto3` · `psycopg2` · `whitenoise` · `django-storages` · `dj-database-url`을 오래된 판으로 고정한다. `settings/production.py`의 `elasticsearch5` 백엔드는 6.0에서 제거됐다. 운영에 올리기 전에 따로 점검해야 한다.
- `base/0008_copy_search_queries`는 명시 pk로 넣으므로 PostgreSQL에서는 시퀀스 보정이 필요하다. 이미 Wagtail 5/6을 거쳐 `wagtailsearch.0008`이 적용된 DB에는 맞지 않을 수 있다(추측). 이 저장소의 DB처럼 2.x에서 한 번에 올리는 경우에만 쓴다.
- 설치는 키트의 `exclude_newer 2026-12-05` 기준이다. 이후 판은 확인하지 않았다.

## 올린 뒤 설치된 판 (`pip list`, `.venv312`, Python 3.12.16, 2026-12-14)
```
Package                  Version
------------------------ ----------
annotated-types          0.8.0
anyascii                 0.3.3
asgiref                  3.13.0
beautifulsoup4           4.15.0
certifi                  2026.11.20
charset-normalizer       3.5.3
defusedxml               0.7.1
django                   6.0.11
django-debug-toolbar     6.3.0
django-dotenv            1.4.1
django-filter            26.2
django-modelcluster      6.5.1
django-ninja             1.8.0
django-permissionedforms 0.1
django-stubs-ext         6.1.2
django-taggit            6.1.0
django-tasks             0.12.0
django-treebeard         5.3.1
djangorestframework      3.18.3
draftjs-exporter         7.3.1
et-xmlfile               2.0.0
filetype                 1.2.0
idna                     3.21
laces                    0.1.2
modelsearch              1.3.2
openpyxl                 3.1.5
pillow                   13.0.0
pillow-heif              1.9.0
pydantic                 2.14.4
pydantic-core            2.50.5
requests                 2.34.2
soupsieve                4.1.4
sqlparse                 0.6.1
swapper                  1.5.0
telepath                 0.3.1
typing-extensions        4.16.0
typing-inspection        0.4.5
tzdata                   2026.6
urllib3                  2.8.0
wagtail                  8.1
wagtail-modeladmin       2.5.0
willow                   1.12.0
```
`pip check`: All installed packages are compatible.
