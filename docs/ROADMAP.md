# 현대화 로드맵 (Wagtail 2.16 → 8.1 · Django 4.0 → 6 · Python 3.10 → 3.12)

- 목적: 현대화(올리기) 작업을 의존 관계와 위험도에 따라 5단계로 나누고, 단계마다 무엇을 · 어떤 순서로 · 무엇으로 검증하고 · 어떻게 리뷰하는지 실무자가 읽고 바로 실행하게 한다
- 작성일: 2026-12-14
- 상태: 승인됨(2026-12-14, 사용자가 「권장안대로 결정 적용」 지시). 결정 D1~D12는 10-6에 기록했다. **올리기 단계 1~5를 2026-12-14에 모두 실행했다**(단계별 기록은 10-1~10-5, 결과 요약은 `docs/upgrade-log.md`). 단계 1~3 리뷰는 10-4에 있고, 최종 리뷰(`baseline-b0` → `stage-5`)는 10-4 끝에 있다.

> 저장 위치: 지시문의 경로가 `~~~`(자리 표시)여서 기존 문서들과 같은 `docs/`에 두었다(CLAUDE.md 2-2). 다른 곳을 원하면 알려 달라.

## 0. 읽는 법

| 알고 싶은 것 | 볼 곳 |
|---|---|
| 왜 · 무엇을 · 언제 끝나나 | 1절 |
| 지금 코드에서 무엇이 문제이고 근거는 무엇인가 | 2 · 3절 |
| 무엇을 고치고 무엇을 건드리지 않나 | 4절 |
| 반드시 지켜야 할 기능 | 5절 |
| 모든 단계에 공통인 작업 루프 · 실패 처리 · 리뷰 | 6절 |
| 단계별로 무엇을 하나 | 7절 (단계 1~5) |
| 사용자가 정해야 할 것 · 막힐 때 되돌아갈 길 | 8 · 9절 |
| 기록 양식(작업하면서 채운다) | 10절 |

## 1. 두괄식 요약

**최상위 목적**: 2022년에 멈춘 bakerydemo를 **유저가 쓰는 기능 · 외부 연동 API 응답 · DB 데이터를 그대로 지킨 채** Wagtail 8.1 · Django 6 · Python 3.12로 올려, 알려진 취약점과 묶인 의존성 문제를 없앤다.

**완료 조건** (CLAUDE.md 1절의 넷과 같다. 하나라도 「충족」이 아니면 끝이 아니다)

| # | 정성 | 정량 · 확인 방법 |
|---|---|---|
| C1 | Wagtail 8.1 · Django 6 · Python 3.12로 돈다 | 새 가상환경 `pip list`: Python 3.12.x · Django 6.x · Wagtail 8.1.x. `manage.py check` 문제 0건 |
| C2 | 유저가 쓰는 기능이 그대로다 | `manage.py test tests` **92개 모두 통과, 0 실패 · 0 오류**. 테스트 · 기대값 변경 0건(`git diff <기준점> -- tests/`에 기대값 변경 없음) |
| C3 | 외부 API 응답과 DB 데이터가 그대로다 | 같은 테스트(API 9 · DATA 5) + 기준점의 DB 복사본에 마이그레이션한 뒤 페이지 31 · 이미지 37 · 연관 행 수가 기준과 같음(7절 단계 3) |
| C4 | 기준점과 올린 결과가 커밋돼 있다 | `git log`에 기준점 커밋과 단계별 커밋, `git status` 깨끗, 태그 `legacy-start` 그대로 |

**로드맵 한 장** (선행 조치 → 5단계. 각 단계는 앞 단계의 완료 조건을 만족해야 들어간다)

| 단계 | 이름 | 한 줄 | 위험 | 끝났다는 증거 |
|---|---|---|---|---|
| 선행 | 기준점 | 테스트 보강 · 커밋 · DB 복사 | 낮음 | 7절 선행 조치 |
| 1 | 새 환경과 의존성 | 목표 판을 설치하고 **무엇이 깨지는지**를 코드 수정 없이 확정 | 중 | 설치 성공 + 실패 목록(기능 ID별) |
| 2 | 코드 호환 이관 | 사라진 · 옮겨진 Wagtail/Django API를 따라가 앱이 **뜨게** 한다 | 높음 | `manage.py check` 0건 + 테스트 DB 생성 |
| 3 | DB · 마이그레이션 이관 | 저장 방식 변경(StreamField)과 기존 DB 데이터를 안전하게 옮긴다 | **가장 높음** | DB 복사본 이관 후 건수 일치 |
| 4 | 기능 보존 회귀 해결 | 실패하는 테스트를 코드로 고쳐 92개를 모두 통과시킨다 | 중 | 전체 통과 |
| 5 | 최종 검증 · 정리 | 완료 조건 넷 확인 · 문서 · 최종 리뷰 | 낮음 | 4개 조건 모두 「충족」 |

## 2. 현재 상태와 확보한 근거

### 2-1. 지금 상태 (실측)

| 항목 | 값 | 확인한 방법 |
|---|---|---|
| 판 | Python 3.10.22 · Django 4.0.10 · Wagtail 2.16.3 · Pillow 9.5.0 | `..\setup\lock-2022.txt`(38개 목록), `requirements/base.txt` |
| 의존성 선언 | `Django>=4.0,<4.1` · `wagtail>=2.16,<2.17` · `wagtailfontawesome>=1.1.3,<1.2` · `django-debug-toolbar>=3.2,<4` | `requirements/base.txt` |
| 테스트 | 92개 모두 통과(약 20초), 기능 55개 중 52개를 검증, FRONT 3개는 보류 | `manage.py test tests`, `check_ids --strict` |
| 매핑 | 기능 55 · 코드 단위 17 · 테스트 92 · 미분류 파일 0 | `tools\check_map.py` |
| 코드 규모 | 앱 파이썬 파일 약 25개 · 템플릿 36개 · 마이그레이션 4앱 16개 | `git ls-files` |
| 새 환경 도구 | `uv 0.13.12` 있음. 셋업 키트 값: 새 Python `3.12.16`, 패키지 날짜 상한 `exclude_newer 2026-12-05` | `uv --version`, `..\setup\kit.json`(읽기만) |

### 2-2. 목표 판의 사실 (공식 문서)

아래는 공식 문서를 읽은 결과다(문서를 읽은 서브에이전트의 보고를 근거로 했고, 원문 전체를 이 문서가 직접 다시 확인한 것은 아니다). 「문서에 없음」은 읽은 페이지에 없었다는 뜻이다.

| 사실 | 출처 |
|---|---|
| Wagtail 8.1은 2026-11-02에 나왔다. Django **5.2 · 6.0 · 6.1**, Python **3.11~3.15**를 지원한다. 8.1은 Python 3.10 지원을 뺐다 | [8.1 릴리스 노트](https://docs.wagtail.org/en/latest/releases/8.1.html), [Upgrading Wagtail](https://docs.wagtail.org/en/stable/releases/upgrading.html) |
| Django 6.0은 Python 3.12 미만을 지원하지 않는다 | [Django 6.0 노트](https://docs.djangoproject.com/en/dev/releases/6.0/) |
| **공식 권고: 한 번에 feature release 하나씩 올린다**(여러 판 뒤처져 있어도). 이유: 어느 판에서 깨졌는지 알 수 있고, 경고가 다음 단계를 안내하며, 스키마 마이그레이션이 한꺼번에 많이 바뀌면 실패할 수 있다. Django · Python 업그레이드는 Wagtail과 **별도 단계**로 하라고 권한다 | Upgrading Wagtail |
| 3.0: `wagtail.core.*` → `wagtail.*`(이름 변경), `edit_handlers` → `wagtail.admin.panels`, 장소별 Panel(StreamFieldPanel · ImageChooserPanel · SnippetChooserPanel)은 `FieldPanel`로 대체, StreamField에 `use_json_field=True`를 더하고 마이그레이션(TextField → JSONField). 도구 `wagtail updatemodulepaths` | [3.0 노트](https://docs.wagtail.org/en/stable/releases/3.0.html) |
| 5.0: 위 옛 경로 · 옛 Panel **제거**. `Query`가 `wagtail.contrib.search_promotions.models`로 이동(앱을 INSTALLED_APPS에 두고 `copy_daily_hits_from_wagtailsearch` 실행). StreamField는 `use_json_field=True` 필수 | [5.0 노트](https://docs.wagtail.org/en/stable/releases/5.0.html) |
| 6.0: `wagtail.contrib.modeladmin` **제거**(대체 패키지 `wagtail-modeladmin`). Elasticsearch 5 · 6 백엔드 제거. `use_json_field`는 효과 없음(항상 JSON). 아이콘 글꼴 제거(SVG 아이콘으로). `wagtail.search.models.Query`의 옛 위치 제거 | [6.0 노트](https://docs.wagtail.org/en/stable/releases/6.0.html) |
| Django 5.0: `USE_L10N` 설정 제거, `pytz` 지원 제거. Django 6.0: `format_html()`을 인자 없이 부르는 것 제거, 기본 자동 키가 BigAutoField로(옛 값은 `DEFAULT_AUTO_FIELD`로 유지) | Django 5.0 · 6.0 노트 |
| 3.0: SQLite는 JSON1 확장이 필요하다. 3.0에서 `PageRevision`이 크면 StreamField 변환이 느리다 | 3.0 노트 |
| **문서에 없음**: `INSTALLED_APPS`의 `'wagtail.core'` 문자열의 처리, `wagtail.contrib.simple_translation` 제거 여부, `wagtailfontawesome` 패키지의 호환 · 대체, django-debug-toolbar의 Django 6 호환, 8.x에서 django-taggit · modelcluster · Pillow의 최소 판 | → 단계 1에서 실제 설치 · 실행으로 확인한다(추측으로 쓰지 않는다) |

## 3. 문제 · 근본 원인 · 영향 · 제약

### 3-1. 이 코드에서 실제로 걸리는 곳 (코드 근거)

| # | 걸리는 것 | 근거(실제 코드) | 근본 원인 | 영향받는 기능(매핑 단위) |
|---|---|---|---|---|
| P1 | 옛 import 경로 `wagtail.core.*` | 앱 코드 9개 파일 13줄(`base/blocks.py` · `base/models.py` · `blog/models.py` · `breads/models.py` · `locations/models.py` · `search/views.py` · `urls.py` · `navigation_tags.py` · `load_initial_data.py`), `INSTALLED_APPS`의 `'wagtail.core'` | 3.0에서 이름 변경, 5.0에서 제거 | 사실상 **모든 기능**(앱이 뜨지 않음): U-BASE-MODELS · U-BREADS · U-BLOG · U-LOCATIONS · U-SEARCH · U-LAYOUT · 전역(urls) |
| P2 | 옛 Panel · edit_handlers | `ImageChooserPanel` · `StreamFieldPanel` · `SnippetChooserPanel` 29곳(4개 모델 파일), `wagtail.admin.edit_handlers` · `images.edit_handlers` · `snippets.edit_handlers` import | 3.0에서 `FieldPanel` 통합, 5.0 제거 | 모델이 로드되지 않음 → 전체 |
| P3 | **마이그레이션 파일이 옛 경로를 import** | 4앱의 `0001_initial.py` · `0002/0003_auto_20170329_0055.py` 8개 파일이 `wagtail.core.blocks/fields/models`를 import | 5.0에서 경로 제거 → **마이그레이션이 실행되지 않음**(테스트 DB도 못 만든다) | 전체. CLAUDE.md는 마이그레이션 수정 전 사용자에게 묻도록 한다(→ 결정 D3) |
| P4 | StreamField 저장 방식 | `StreamField(...)` 7곳(`base` 4 · `blog` 1 · `breads` 1 · `locations` 1 — 모델 정의 기준) 모두 `use_json_field` 없음 = TextField 저장 | 5.0이 TextField 방식을 더는 지원하지 않음 | 홈 · 일반 페이지 · 빵 · 블로그 · 지점 · 폼 본문. **DB 데이터가 바뀌는 유일한 변경** |
| P5 | `modeladmin` | `settings/base.py`의 `wagtail.contrib.modeladmin`, `base/wagtail_hooks.py` | 6.0에서 제거 | 관리 화면(테스트 없음 · U-ADMIN-HOOKS) |
| P6 | `Query` 위치 | `search/views.py`의 `from wagtail.search.models import Query`, 테스트의 `tests/helpers/compat.py`도 같은 경로 | 5.0 이동, 6.0 제거 | F-SEARCH-001~006 · 검색어 기록 · 테스트 공통부품 |
| P7 | 옛 설정 | `USE_L10N = True`, `django-debug-toolbar<4`, `wagtailfontawesome`(템플릿 `includes/head.html`이 `{% load wagtailfontawesome %}`) | Django 5.0 제거 · 패키지 호환 미확인 · 아이콘 글꼴 제거(6.0) | 전체(설정) · 아이콘(F-FRONT-003, 보류) |
| P8 | 묶인 의존성 | Wagtail 2.16이 Pillow < 10으로 묶고 Pillow 9.5는 Python 3.12 설치 파일이 없음(CLAUDE.md 1절) | 의존성 사슬 | 설치 자체(단계 1) |
| P9 | 알려진 취약점 100건 이상 · 지원 끝난 JS | CLAUDE.md 1절 | 판이 멈춤 | 보안(C1이 해결). JS(jQuery 1.12.4 · bootstrap 3.3.7)는 **이 로드맵의 범위 밖**(결정 D8) |
| P10 | 운영 설정 | `settings/production.py`의 `elasticsearch5` 백엔드(6.0에서 제거), `requirements/production.txt` | 6.0 제거 · 오래된 고정 판 | 테스트가 쓰지 않는 운영 경로. 범위 밖으로 보고만(결정 D9) |

### 3-2. 기술 제약

1. **테스트는 새 DB에서만 돈다.** 테스트는 마이그레이션으로 빈 DB를 만들고 `load_initial_data`로 채운다. 그래서 **기존 `bakerydemodb`를 올린 데이터 이관(P4)은 어떤 테스트도 확인하지 않는다.** → 단계 3에서 DB 복사본으로 따로 검증해야 한다(7절 선행 조치 S-d, 단계 3).
2. 공식 권고(한 번에 한 판)와 프로젝트 목표(한 번에)가 **충돌한다.** → 한 번에 시도하되 막히면 판을 나눠 올린다(9절). 결정 D2.
3. 올리는 동안 **테스트와 기대값은 고치지 않는다**(CLAUDE.md 4-1). 그래서 테스트가 Wagtail 경로를 직접 부르지 않도록 이미 `tests/helpers/compat.py` 한 곳으로 모았다. 단, 그 파일의 `Query` 가져오기는 아직 옛 경로뿐이라 **올리기 전에** 보강해야 한다(선행 조치 S-a).
4. `..\setup`은 읽기 전용이다. 배포 파일(Docker · Vagrant · Procfile 등)은 범위 밖이다.
5. `pip`(설치)는 실행 전에 사용자 확인이 필요하다. 커밋 · 태그 · 푸시는 사용자가 한다.
6. **렌더 결과가 판마다 달라질 수 있다**(예: 리치 텍스트 출력 모양, API JSON 필드). 이는 코드(템플릿 · 설정)로 원래 모양을 지키도록 고치고, 기대값을 바꾸지 않는다. 어떤 차이가 나올지는 지금 알 수 없다(추측 금지, 단계 1~4에서 실측).

## 4. 변경 범위 — 바꿀 것 · 바꾸지 않을 것

| 구분 | 대상 | 단계 |
|---|---|---|
| **바꾼다** | `requirements/base.txt`(와 `requirements.txt`) | 1 |
| | `bakerydemo/**/*.py`(마이그레이션 제외): import 경로, Panel, `Query`, `modeladmin` 대체, 설정 | 2 |
| | `bakerydemo/settings/base.py`(`dev.py`): `INSTALLED_APPS`, `USE_L10N`, debug-toolbar, 아이콘 패키지 | 2 |
| | `bakerydemo/templates/includes/head.html`(아이콘 로드), 렌더 차이가 나는 템플릿 | 2 · 4 |
| | 4앱 `migrations/*.py`의 import 경로와 StreamField JSON 변환 마이그레이션 **(사용자 승인 필요 — D3)** | 2 · 3 |
| | `docs/upgrade-log.md` · `docs/code-map.json`(새 · 옮긴 파일 글롭만) · 이 문서의 기록란 | 전 단계 |
| **바꾸지 않는다** | `tests/` 전체와 기대값(`docs/FEATURE_CHECKLIST.md` · `docs/test-map.md` · `docs/features.md`의 기능 내용) | 전 단계 |
| | `bakerydemo/base/fixtures/**`(초기 데이터), `load_initial_data`의 **동작**(경로 import만 허용) | — |
| | 배포 · 개발 환경 파일(Docker · Vagrant · Procfile · `.travis.yml` · `app.json`), `requirements/production.txt` | — |
| | `..\setup\`, 태그 `legacy-start`, `.claude/` 스킬(별도 요청 없이는) | — |
| | 기능 추가 · 리팩터링 · 포맷 정리 · 보이는 버그 수정(S-01 등 의심 동작 포함) | — |
| **보고만 한다** | jQuery · bootstrap JS 교체(D8), 운영 설정(D9), 눈에 띈 다른 문제 | — |

의존 관계 요약: **설정 · 마이그레이션 · import 경로**는 모든 기능이 의존한다(`code-map.json`의 `global`). 그래서 단계 1~3의 변경은 선별 실행이 아니라 **전체 회귀**로 간다(5절 아래 6-3). 선별 실행은 단계 4(템플릿 · 뷰 · 렌더 차이)에서 효과가 크다.

## 5. 반드시 지킬 기능 (보존 체크리스트)

원본: `docs/features.md`(기능), `docs/test-map.md`(테스트), `docs/FEATURE_CHECKLIST.md`(기대값 근거). 아래는 단계마다 보는 요약이다. **92개 테스트의 기대값이 곧 「그대로」의 정의다.**

| DOMAIN | 지킬 것 | 기능 ID | 테스트 수 | 올리면서 특히 위험한 곳 |
|---|---|---|---|---|
| HOME | 홈 구역 · 메뉴 · 푸터 · 일반 페이지 · 404 · 제목/SEO · 게시/예약/만료 반영 · 비밀번호 · 리디렉션 | F-HOME-001~015 | 27 | 템플릿 태그(메뉴) · 리치텍스트 · 사이트 설정 · 리디렉션 미들웨어 |
| BREADS | 목록 · 쪽 나누기(12개) · 이동 링크 · 상세 · 속성 | F-BREADS-001~005 | 10 | 쪽 나누기 링크 모양(`?page=&page=N`, 의심 S-04) · 이미지 렌더 |
| BLOG | 목록 · 태그 · 상세 · 이동 | F-BLOG-001~006 | 14 | 태그(taggit) · 라우트(`RoutablePageMixin`) |
| LOCATIONS | 목록 · 영업 중/종료 · 시간표 · 주소/지도 | F-LOCATIONS-001~004 | 9 | 시간 비교(S-01 화/목 닫힘) · 좌표 오류 500(S-05) |
| GALLERY | 이미지 목록 · 소개문 | F-GALLERY-001~002 | 5 | 컬렉션 · 이미지 태그 |
| FORM | 항목 표시 · 오류 · 제출 · 메일 | F-FORM-001~003 | 7 | 폼 제출 저장 방식(JSON, 3.0 변경) · 오류 문구(S-03) |
| SEARCH | 결과 · 없음 · 쪽 나누기 · 기록 · 공백 500 | F-SEARCH-001~006 | 6 | **`Query` 이동(P6)** · 검색어 기록 · DB 검색 백엔드(S-02, S-10) |
| API | 페이지 · 이미지 · 문서 · 사이트맵 · 오류 JSON | F-API-001~007 | 9 | JSON 필드 모양 · 오류 문구 · 사이트 주소(`127.0.0.1:8000`) |
| DATA | 페이지 31 · 이미지 37 · 연관 행 · 기본 사이트 교체 | F-DATA-001~004 | 5 | 초기 데이터 적재(`load_initial_data`) · StreamField 데이터 |
| FRONT | 모바일 메뉴 · 하위 메뉴 · 아이콘 | F-FRONT-001~003 (보류) | 0 | **자동 테스트 없음** → 단계 5에서 사람이 눈으로 확인 |

고정한 의심 동작(고치지 않는다): S-01 화·목 영업 중에도 닫힘 · S-02 공백 검색 500 · S-03 폼 일부 오류 문구 없음 · S-04 쪽 링크 모양 · S-05 쉼표 없는 좌표 500 · S-10 두 낱말 검색 빈 결과. 올린 뒤 이 값이 달라지면 「버그가 고쳐졌다」로 넘기지 말고 **기능 변화로 보고**하고 사용자가 정한다.

## 6. 모든 단계에 공통인 작업 방식

### 6-1. 작은 변경 루프 (변경 하나마다)

```
① 영향 분석(작업 전)   tools\impact.py --base <직전 단계 커밋>            → 계획만 출력
② 변경                 한 가지 원인만, 원인에 직접 관련된 코드만
③ 영향 분석(작업 후)   tools\impact.py --base <직전 단계 커밋>
④ 선별 실행            tools\impact.py --base <직전 단계 커밋> --run
⑤ 실패하면 6-2, 통과하면 기록(10-1)하고 다음 변경
```
- **단계 1부터 올리기의 모든 명령은 새 환경의 Python(`.venv312/Scripts/python.exe`)으로 돌린다**(`impact.py`를 그 Python으로 부르면 테스트도 그 환경에서 돈다). 옛 `.venv`는 옛 사이트 대조용이다.
- `<직전 단계 커밋>`은 단계 시작 때 만든 커밋이다(선행: 기준점 `B0` = 커밋 `5373676`, 태그 `baseline-b0`). 도구가 변경 파일을 기능 → 테스트로 풀어 **그 테스트만** 돌린다.
- 도구는 **영향 범위를 확정할 수 없으면 전체 테스트**를 돌린다(설정 · 라우팅 · 의존성 · 마이그레이션 · 초기 데이터 · 테스트 공통부품 · 미분류 · 테스트 없는 기능). 이 올리기 작업의 앞 단계는 거의 전부 여기에 해당한다. 정상이다.
- 새 · 옮긴 · 지운 소스 파일은 `docs/code-map.json`의 글롭을 같이 맞추고 `tools\check_map.py`의 「미분류」를 0으로 만든다.

### 6-2. 테스트가 실패하면 (원인 추적 → 해결 → 재검증)

1. **재현**: 실패한 테스트 하나만 다시 돌린다(`manage.py test tests.test_x.Class.test_y`). 실패 메시지(기대값 vs 실제값)를 기록란(10-2)에 그대로 붙인다.
2. **분류**: 실제 출력이 옛 사이트와 **무엇이 다른가**를 본다.
   - (가) 올린 판이 일부러 바꾼 동작 → 코드(템플릿 · 설정 · 뷰)로 **옛 출력을 되살린다**.
   - (나) 우리 코드가 새 API를 잘못 쓴 것 → 코드를 고친다.
   - (다) **테스트 자체가 틀렸다**고 판단되는 경우(옛 사이트에서도 비결정적이었던 값 등) → **고치지 말고 멈춘다.** 근거(파일:줄 · 실제 출력 · 옛 사이트와의 비교)를 달아 사용자에게 보고한다.
3. **근거 찾기**: 해당 Wagtail · Django 릴리스 노트(2-2의 출처)와 실제 코드를 확인한다. 안 읽고 짐작하지 않는다.
4. **수정 원칙**: 원인에 직접 관련된 코드만, 어떤 입력에도 맞게 고친다. **테스트 값에 맞춘 분기 · 상수는 쓰지 않는다**(테스트를 속이는 것). 기능 명세 · 기대값을 바꾸지 않는다.
5. **재검증**: 고친 테스트 → 같은 기능의 테스트 → `impact.py --run`. 다른 기능이 새로 깨지면 되돌려 보고 원인을 다시 찾는다.
6. **같은 곳에서 3번 막히면** 억지로 진행하지 말고 멈춰 보고한다(막힌 곳 · 시도한 것 · 근거). 판을 나눠 올릴지는 사용자가 정한다(9절).

### 6-3. 영향 범위와 전체 회귀 규칙

| 상황 | 실행 |
|---|---|
| 템플릿 · 뷰 · 태그 하나 | `impact.py --run`(선별) |
| 설정 · 의존성 · 마이그레이션 · import 경로 · 초기 데이터 · urls | 전체(`manage.py test tests`) — 도구가 자동으로 전체로 보낸다 |
| 도구가 「미분류」 · 「미측정」이라고 알림 | 전체 + 사용자에게 보고(매핑 누락) |
| 단계 종료 | 전체 + 세 검사: `impact.py --final --run` |
| 최종(단계 5) | 위 + 완료 조건 넷 확인(`verify-done`) |

### 6-4. 단계 종료 게이트 (리뷰 후에만 다음 단계로)

1. 단계의 **완료 조건**이 모두 「충족」인지 확인한다(명령 출력 근거).
2. `tools\impact.py --final --run`: 전체 테스트 + `check_ids --strict` + `check_test_standard` + `check_map`.
3. **사용자가 단계 커밋을 만든다**(제안 명령은 7절 각 단계 끝). 스킬 · 에이전트는 커밋하지 않는다.
4. **코드 리뷰**: `review-stage` 스킬을 호출한다(아래 6-5). 직전 단계 커밋부터의 git diff를 **이 대화를 모르는 리뷰어**가 직접 읽는다.
5. 리뷰 결과를 이 문서 **10-4(리뷰 누적 기록)**에 붙인다. **필수 수정이 0건**이고 단계 완료 조건이 충족돼야 다음 단계로 간다. 필수 수정이 있으면 6-2 루프로 고치고 3~5를 다시 한다.
6. 사용자가 「다음 단계 진행」을 승인한다(CLAUDE.md 1절).

### 6-5. 리뷰 스킬 사용과 알려진 불일치

- 사용할 스킬은 `review-stage`다(CLAUDE.md 5-4). 입력에 넣을 것: ① 비교 기준(직전 단계 커밋) ② 이 문서의 해당 단계 절(`docs/ROADMAP.md` 7절 단계 N: 완료 조건 · 변경 범위) ③ 보존 기능 표(5절) ④ 10-3의 단계 실행 기록.
- **불일치(결정 D7, 해결함)**: 사용자 스킬 `review-diff`는 다른 프로젝트의 파일 배치(`docs/request-N.md` · `harness/CONTRACT-N.md` · `check.py` · 태그 `baseline-N` · 저장은 `notes/review-N.md`)를 가정한다. 이 저장소에는 그 파일이 없다. 그래서 **사용자 스킬은 건드리지 않고** 이 프로젝트용 스킬 `review-stage`(`.claude/skills/review-stage/SKILL.md`)를 만들었다. 입력 · 검사 명령(`impact.py --final`) · 저장 위치(10-4)가 이 문서에 맞고, 이 문서의 단계 종료 게이트(6-4)는 `review-stage`를 쓴다. 호출 예: `/review-stage 단계 2, 기준 S1, 이번 커밋 S2`.
- 리뷰가 보는 것(스킬 기준): 약속한 범위(4절의 「바꾸지 않는다」를 어기지 않았나) · 기능이 그대로인가(5절) · 요청을 끝냈나(완료 조건) · 코드가 일반적인가(테스트 값에 맞춘 분기 없음). 리뷰는 파일을 고치지 않는다.
- 리뷰 보고에는 반드시 **통과 · 실패 · 미실행 테스트 수**, git diff 요약, 변경 사유, 기능 보존 여부, 잔여 위험이 있어야 한다(10-4 양식).

### 6-6. 보고

단계 종료 보고는 CLAUDE.md 2-1의 네 항목(한 일 / 확인 결과 / 남은 위험 · 모르는 것 / 다음 단계 제안)과 2-1-1의 `upgrade-deps` 줄을 따른다. 상태 말은 「충족 / 미충족 / 확인 못 함 / 추측」만 쓴다.

## 7. 단계

> 모든 단계의 시작 전 공통: `git status`가 깨끗한가, 직전 단계 커밋이 있는가, 리뷰 게이트(6-4)를 통과했는가, 이 단계의 선행 결정(8절)이 끝났는가.

### 선행 조치 — 기준점 (`snapshot-baseline`, 올리기 전에 끝낼 것)

| 항목 | 내용 |
|---|---|
| 목적 | 막히면 돌아올 곳을 만든다. 이것이 없으면 올리기를 시작하지 않는다(CLAUDE.md 4-1) |
| 해야 할 일 | **S-a** `tests/helpers/compat.py`가 `Query`를 옛 경로만 가져오므로 새 경로(`wagtail.contrib.search_promotions.models`)도 시도하게 보강한다(고정 단계에서만 테스트 수정 가능). **S-b** `docs/features.md`의 「확인 필요」 2번이 DOMAIN을 「제안」이라 쓴 낡은 문장을 현재(승인)에 맞게 정리한다. **S-c** 현재 세 검사 · 전체 테스트 통과를 확인하고 DB를 복사해 `docs/baseline.md`에 기록한다(`bakerydemodb.baseline` 같은 git 무시 이름 — `.gitignore` 규칙 확인 필요). **S-d(제안)** DB 건수 스냅샷 도구(`tools/db_snapshot.py`): 페이지 · 이미지 · 연관 행 · 검색어 기록 · 폼 제출의 건수와 StreamField 본문의 해시를 JSON으로 저장 · 비교한다. 단계 3의 증거로 쓴다 |
| 완료 조건 | `impact.py --final --run` 통과 · `baseline.md` 기록 · 사용자가 커밋 `B0`(기준점) 생성 |
| 사용자가 할 일 | `git add -A && git commit`(제안, 메시지 예: 「테스트 하네스와 기준점」) |
| 참조 | 모든 기능 · 모든 테스트 92 · `snapshot-baseline` 스킬 |

**진행 상태 (2026-12-14)**

| 항목 | 상태 | 근거 |
|---|---|---|
| S-a `compat.py`의 `Query` 가져오기 보강 | 끝 | 새 경로(`wagtail.contrib.search_promotions.models`)를 먼저, 없으면 옛 경로. 2.16에서 같은 클래스임을 확인(`compat.Query is wagtail.search.models.Query` → True). 전체 92개 통과 |
| S-b `features.md` 「확인 필요」 2번의 낡은 문장 | 끝 | DOMAIN이 「승인」이라고 고침 |
| S-c 전체 테스트 · 검사 통과 · DB 복사 · `baseline.md` 기록 | 끝(커밋 제외) | `impact.py --final --run` 통과, DB 복사본 `data/bakerydemodb.baseline`(git 무시: `.gitignore`의 `/data`), 해시 일치. 기록은 `docs/baseline.md` |
| S-d `tools/db_snapshot.py` | 끝 | 기준 스냅샷 `data/baseline-snapshot.json`(테이블 77 · 행 1134 · 페이지 31 · 이미지 37 · 본문 해시 28). 원본 DB와 비교해 불일치 0. 일부러 이미지 1건 삭제 · 블로그 본문 1글자 변경한 복사본으로 **불일치를 잡는 것도 확인** |
| D7 `review-stage` 스킬 | 끝 | `.claude/skills/review-stage/SKILL.md` |
| **기준점 커밋 `B0`** | **사용자가 해야 함** | 아래 제안 명령. 커밋이 있어야 단계 1을 시작할 수 있다(CLAUDE.md 4-1) |

제안 명령(사용자가 직접 실행): `git add -A` → `git commit -m "테스트 하네스와 올리기 기준점"` → (선택) `git tag baseline-b0`. 단계 비교 기준 이름 `B0`는 이 커밋(또는 태그)이다. `legacy-start` 태그는 건드리지 않는다.

---

### 단계 1 — 새 환경과 의존성 (깨질 곳 지도 만들기)

| 항목 | 내용 |
|---|---|
| **작업 목적** | 코드를 하나도 고치지 않고, 목표 판이 **설치되는지**와 **무엇이 깨지는지**를 확정한다. 이후 단계의 작업 목록을 근거 있는 목록으로 바꾼다 |
| **선행 조건** | 기준점 커밋 `B0` · DB 복사 완료 · 결정 D2(한 번에 시도) · D6(Django 6.0/6.1) · D5(아이콘 패키지) 확인 · `pip`/`uv` 설치에 대한 사용자 확인 |
| **해결 대상** | P8(묶인 의존성) · 설치 불가 · 「무엇이 깨지나」를 모르는 상태 |
| **변경 범위** | `requirements/base.txt`(필요하면 `requirements.txt`)만. 새 가상환경은 저장소 안 `.venv312`(git이 무시: `.venv*/`). **앱 코드 · 설정 · 테스트 변경 없음.** 기존 `.venv`는 지우지 않는다 |

**작업 방법**
1. 새 환경 만들기(실행 전 사용자 확인): `uv venv --python 3.12 .venv312`. 패키지 날짜 상한은 셋업 키트 값(`2026-12-05`)과 같게 한다(`..\setup\kit.json` 읽기만).
2. `requirements/base.txt`를 목표 판으로 고친다(예: `wagtail>=8.1,<8.2`, `Django>=6.0,<6.1`(또는 6.1 — D6), `django-debug-toolbar`는 Django 6을 지원하는 판 확인 후 갱신, `wagtailfontawesome`은 그대로 설치해 보고 실패 · 경고를 기록). **`production.txt`는 건드리지 않는다.**
3. 설치한다: `uv pip install -p .venv312\Scripts\python.exe -r requirements\base.txt`. 충돌이 나면 **메시지를 그대로** `docs/upgrade-log.md`에 적고 풀리는지 본다(예: taggit · modelcluster · Pillow의 판). 풀 수 없으면 억지로 진행하지 않고 멈춰 보고한다(9절).
4. 설치된 판을 기록한다: `pip list` 전체를 `upgrade-log.md`에 붙인다.
5. 깨짐 목록(**실패 인벤토리**)을 만든다. 코드는 그대로 둔 채:
   - `.venv312\Scripts\python.exe -X utf8 -W default manage.py check` → 오류 · 경고를 모은다(예상: `wagtail.core` import 실패로 즉시 실패).
   - `-W error::DeprecationWarning`으로 import만 돌려 첫 실패 지점을 분류한다.
   - `manage.py test tests`를 돌려 **오류 · 실패를 기능 ID별로 분류**한다(`docs/test-map.md`로 테스트 → 기능). 대부분 「앱이 뜨지 않음」 하나로 모일 것이다(추측).
6. 인벤토리를 10-3 단계 1 기록란과 `upgrade-log.md`에 적는다. 「문서에 없음」 항목(2-2 마지막 줄)의 답을 실제 출력으로 채운다.

| 항목 | 내용 |
|---|---|
| **예상 결과** | 설치는 성공(또는 충돌 원인이 명확). `manage.py check`는 import 오류로 실패. 테스트는 대량 오류. 코드 변경 0 |
| **완료 조건** | ① `pip list`: Python 3.12.x · Django 6.x · Wagtail 8.1.x 확인(C1의 앞부분) ② 설치 충돌 0건(또는 풀 수 없는 충돌의 원인 · 대안을 사용자에게 보고) ③ 실패 인벤토리가 **기능 ID별로** 정리됨 ④ `git diff B0 --stat`에 `requirements/`와 `docs/` 말고 변경 없음 ⑤ 「문서에 없음」 4건의 실제 답 기록 |
| **기능 ID** | 인벤토리 대상은 전체(F-HOME-001 ~ F-DATA-004). 직접 변경 영향: 없음(설치만) |
| **관련 코드 단위** | `requirements/**`(global) — `code-map.json`의 `global` 규칙 |
| **테스트 · 하네스** | `impact.py --base B0`(계획: 전역 → 전체) · `manage.py test tests`(인벤토리용, **실패가 정상**) · `check_map` · `check_ids --strict` 통과 |
| **커밋 제안** | 「단계 1: 목표 판 설치와 실패 인벤토리」 → 커밋 `S1` |
| **리뷰 중점** | 범위(요구 사항 외 변경 없음) · 인벤토리가 사실에 근거하는가(추측 표시 구분) |

---

### 단계 2 — 코드 호환 이관 (앱이 뜨게 한다)

| 항목 | 내용 |
|---|---|
| **작업 목적** | 사라지거나 옮겨진 API를 따라가 `manage.py check`가 통과하고 테스트 DB가 만들어지게 한다. 동작을 바꾸지 않는 **기계적인 변경부터** 한다 |
| **선행 조건** | 단계 1 완료 + 리뷰 통과 + 커밋 `S1` · **결정 D3(마이그레이션 import 경로 수정 승인) · D4(modeladmin 처리) · D5(아이콘)** |
| **해결 대상** | P1 · P2 · P3(import 경로 부분) · P5 · P6 · P7 |
| **변경 범위** | `bakerydemo/**/*.py`(마이그레이션은 **import 줄만**), `settings/base.py`(`dev.py`), `urls.py`, `templates/includes/head.html`, `requirements/base.txt`(modeladmin 대체 패키지) . **스키마를 바꾸는 새 마이그레이션은 만들지 않는다(단계 3)** |

**작업 방법** — 작은 변경마다 6-1 루프. 아래 순서는 의존 관계(많은 것이 의존하는 이름부터 → 화면 · 관리 화면 순)로 정했다.
1. **2-A 이름 변경**: `wagtail.core.*` → `wagtail.*`(9개 파일 13줄), `urls.py`의 `wagtail.core.urls` → `wagtail.urls`, `INSTALLED_APPS`의 `'wagtail.core'`. 3.0이 제공하는 `wagtail updatemodulepaths`를 **먼저 `--list`로 검토**하고 결과를 눈으로 확인한 뒤 적용한다(도구가 마이그레이션까지 건드리면 D3 범위만 허용). `INSTALLED_APPS` 항목은 공식 문서에 없어 **실행으로 확인**한다.
2. **2-B 마이그레이션 import 경로**(D3 승인 후): 8개 파일의 `wagtail.core.blocks/fields/models` import 줄만 새 경로로. **필드 정의 · 의존성(dependencies) · 연산은 바꾸지 않는다.** 이것이 되어야 테스트 DB가 만들어진다.
3. **2-C Panel**: `StreamFieldPanel` · `ImageChooserPanel` · `SnippetChooserPanel` 29곳 → `FieldPanel`, `edit_handlers` → `wagtail.admin.panels`.
4. **2-D `Query` 이동**: `search/views.py`의 import를 `wagtail.contrib.search_promotions.models`로. `INSTALLED_APPS`에는 이미 `search_promotions`가 있다(설정 확인됨). 데이터 이관은 단계 3.
5. **2-E 설정 · Django 6**: `USE_L10N` 줄 제거, `DEFAULT_AUTO_FIELD`는 현재 `AutoField`로 **명시돼 있어 유지**(Django 6의 기본값 변경에 영향 없음), debug-toolbar 판에 맞춰 설정 확인.
6. **2-F modeladmin**(D4): 권장안은 `wagtail-modeladmin` 패키지를 `requirements/base.txt`에 더하고 `INSTALLED_APPS`와 `wagtail_hooks.py`의 import만 바꾸는 것(관리 메뉴 동작 보존, 변경 최소).
7. **2-G 아이콘 패키지**(D5): `wagtailfontawesome`이 설치 · 동작하면 유지, 아니면 대체 후보를 실제로 확인해 결정한다. 화면 확인은 단계 5.
8. 매 변경 후 `manage.py check`와 `makemigrations --check --dry-run`(**출력만 읽고 파일은 만들지 않는다**. 나오는 변경 목록은 단계 3의 입력).

| 항목 | 내용 |
|---|---|
| **예상 결과** | `manage.py check` 통과, 테스트 DB 생성 가능, 테스트 대부분이 **실행되기 시작**(일부는 렌더 차이로 실패). `makemigrations --check`가 StreamField 변경(P4)을 보고 |
| **완료 조건** | ① `manage.py check` 문제 0건 ② `manage.py test tests`가 **오류 없이 시작**(import · 마이그레이션 오류 0, 실패는 허용) ③ 남은 실패 목록을 기능 ID별로 기록 ④ `git diff S1 -- tests/ docs/features.md docs/test-map.md docs/FEATURE_CHECKLIST.md` 변경 0 ⑤ 마이그레이션은 import 줄 외 변경 0(`git diff`로 확인) ⑥ `check_map`의 「미분류」 0 |
| **기능 ID** | 전체. 직접 변경: F-SEARCH-001~006(P6) · F-HOME-*(P1 · 레이아웃) · F-DATA-*(`load_initial_data`) · 관리 화면(미측정) |
| **관련 코드 단위** | U-BASE-MODELS · U-BREADS · U-BLOG · U-LOCATIONS · U-BLOCKS · U-SEARCH · U-ADMIN-HOOKS · U-LAYOUT(태그) · global(settings · urls · migrations · management) |
| **테스트 · 하네스** | 각 변경 후 `impact.py --base S1 --run`(대부분 전체로 간다) · 단계 종료 `impact.py --final --run`(이 시점엔 일부 실패가 남아도 되며, **실패 수를 기록**한다) |
| **커밋 제안** | 2-A~2-G를 쪼개 커밋해도 된다(사용자 결정). 단계 종료 커밋 `S2` |
| **리뷰 중점** | 「기계적 변경만 했나」(동작 변경이 섞이지 않았나) · 마이그레이션 변경이 import 줄뿐인가 · 테스트 불변 |

---

### 단계 3 — DB · 마이그레이션 이관 (가장 위험한 단계)

| 항목 | 내용 |
|---|---|
| **작업 목적** | StreamField 저장 방식(TextField → JSON) 변경과 Wagtail 내부 스키마 변경을 **기존 데이터를 잃지 않고** 옮긴다. 테스트가 확인하지 못하는 영역(2-2 제약 1)을 DB 복사본으로 직접 검증한다 |
| **선행 조건** | 단계 2 완료 + 리뷰 통과 + `S2` · 기준점의 DB 복사본 · **결정 D3(새 마이그레이션 생성 승인)** · (제안 S-d) `tools/db_snapshot.py` |
| **해결 대상** | P4(StreamField JSON) · 검색어 기록 이관(P6 데이터) · Wagtail 내부 마이그레이션 연쇄 · P3의 나머지 |
| **변경 범위** | 4앱 `migrations/`에 **새 마이그레이션 파일 추가**(기존 파일 수정 금지), 모델의 `StreamField` 정의(필요 시 `use_json_field`), 검색어 기록 이관 절차 문서화. 운영 데이터가 아니라 **복사본에서만** 실행 |

**작업 방법**
1. 사전 스냅샷: 기준 DB 복사본에서 건수를 기록한다(페이지 · 이미지 · 컬렉션 · 폼 제출 · 검색어 · 연관 행 · StreamField 본문 해시). 기준값: 페이지 31 · 이미지 37 · 컬렉션 4 · 폼 제출 1 · 검색어 3 · 빵 11 · 블로그 6 · 지점 6 · 영업시간 42 · 태그 연결 12 · 저자 연결 8(`tests/test_data.py`와 `baseline.md` 근거).
2. 복사본에서 **스키마만 먼저** 보기: `makemigrations --dry-run -v 3`으로 생성될 변경 목록을 확인한다. 어떤 연산(AlterField 등)이 데이터를 잃는지 읽는다. 공식 노트의 경고(3.0): 로그 항목의 `data_json → data`는 RemoveField/AddField가 아니라 AlterField+RenameField여야 한다.
3. D3 승인 후 마이그레이션을 **생성**하고 파일을 읽어 검토한다. **복사본**에서 `migrate`. SQLite가 JSON1을 지원하는지(`sqlite3.sqlite_version` · JSON 함수 호출) 먼저 확인한다.
4. 사후 스냅샷과 비교: 건수 **전부 일치**, StreamField 본문의 의미 동일(해시 또는 렌더 비교).
5. 검색어 기록: `copy_daily_hits_from_wagtailsearch` 실행 필요 여부를 확인하고(5.0 노트) 검색어 3건이 보존되는지 본다.
6. **빈 DB 경로**도 확인: 테스트 DB는 빈 DB에서 마이그레이션을 처음부터 돌린다. 새 마이그레이션 포함 전체 체인이 빈 DB에서 성공하는지 본다.
7. 막히면(예: Wagtail 내부 마이그레이션이 2.16 상태에서 이어지지 않음) **강행하지 않는다.** 9절의 단계 분할로 간다(추측: 한 번에 건너뛰기는 실패할 수 있음 — 공식 권고가 바로 이 위험을 든다).

| 항목 | 내용 |
|---|---|
| **예상 결과** | 복사본의 데이터 건수 일치, 새 마이그레이션이 빈 DB · 복사본 모두에서 성공. StreamField 본문이 JSON으로 저장됨 |
| **완료 조건** | ① 복사본 이관 후 스냅샷 비교 **불일치 0**(페이지 31 · 이미지 37 등) ② 빈 DB에서 `migrate` 성공 ③ `makemigrations --check`가 더 이상 변경을 만들지 않음 ④ 기존 마이그레이션 파일은 2-B의 import 줄 외 변경 0(새 파일만 추가) ⑤ 원본 `bakerydemodb`는 변경되지 않음(복사본에서만 작업) ⑥ 데이터 손실 가능성이 있는 연산이 있으면 근거와 함께 기록 |
| **기능 ID** | F-DATA-001~004 · F-HOME-001~015 · F-BREADS-004/005 · F-BLOG-006 · F-LOCATIONS-* · F-FORM-003(제출 저장) · F-SEARCH-005(검색어 기록) — **StreamField를 쓰는 모든 본문 기능** |
| **관련 코드 단위** | U-BASE-MODELS · U-BREADS · U-BLOG · U-LOCATIONS · U-BLOCKS · global(migrations · fixtures) |
| **테스트 · 하네스** | 전체 회귀(`impact.py --final --run`) + 복사본 스냅샷 비교(S-d 도구 또는 수동 기록). 테스트는 빈 DB만 검증한다는 한계를 보고에 쓴다 |
| **커밋 제안** | 「단계 3: DB 이관 마이그레이션」 → `S3` |
| **리뷰 중점** | 새 마이그레이션의 데이터 보존(연산 하나하나) · 원본 DB 불변 · 테스트가 못 재는 부분의 정직한 표시 |

---

### 단계 4 — 기능 보존 회귀 해결 (92개를 모두 통과)

| 항목 | 내용 |
|---|---|
| **작업 목적** | 앱이 뜬 뒤 남은 테스트 실패를 **코드로** 고쳐, 사이트의 출력이 옛 사이트와 같게 한다 |
| **선행 조건** | 단계 3 완료 + 리뷰 통과 + `S3` · 실패 인벤토리(단계 2~3 기록) |
| **해결 대상** | 판 변경에 따른 렌더 · API · 검색 · 폼 · 메일 · 사이트 설정의 차이(3-2의 6번) |
| **변경 범위** | `bakerydemo/**`의 템플릿 · 뷰 · 템플릿 태그 · 설정 · 모델 메서드. **테스트 · 기대값 변경 금지**, 기능 추가 · 리팩터링 금지 |

**작업 방법** — 도메인 순서는 **다른 것이 의존하는 것부터**:
1. **DATA**(F-DATA-001~004): `load_initial_data`가 깨지면 SeedCase를 쓰는 모든 테스트가 죽는다. 가장 먼저 고친다. (`tests.test_data`)
2. **HOME · 레이아웃**(F-HOME-001~015): 모든 화면의 틀(메뉴 · 푸터 · 브레드크럼 · 제목). (`tests.test_home`)
3. **BREADS · BLOG · LOCATIONS**: 모델 · 템플릿 단위. (`tests.test_breads` · `test_blog` · `test_locations`)
4. **GALLERY · FORM**: (`tests.test_gallery` · `test_form`) — 폼 제출 저장(JSON) 변경 주의.
5. **SEARCH**: (`tests.test_search`) — `Query` 이동 후 검색어 기록 · DB 검색 결과 순서.
6. **API**: (`tests.test_api`) — JSON 필드 · 오류 문구 · 사이트맵.
7. 도메인 하나가 끝날 때마다 `impact.py --run`으로 영향 테스트를 확인하고, 마지막에 전체를 돌린다.
8. 실패는 6-2 절차로 처리하고 모든 실패를 10-2에 기록한다. 「테스트가 틀렸다」(6-2 (다))는 고치지 말고 멈춰 보고한다.

| 항목 | 내용 |
|---|---|
| **예상 결과** | 92개 통과. 어떤 차이가 나왔고 어떻게 옛 출력으로 되살렸는지가 10-2에 남음 |
| **완료 조건** | ① `manage.py test tests` **92 통과 · 0 실패 · 0 오류 · 0 건너뜀** ② `git diff B0 -- tests/` 에 기대값 변경 0(`tests/` 전체 변경 0이어야 함) ③ 의심 동작(S-01 · S-02 · S-03 · S-04 · S-05 · S-10)이 **그대로**(해당 케이스 통과) ④ 세 검사 통과 ⑤ 모든 실패가 10-2에 원인 · 수정 · 재검증으로 기록 |
| **기능 ID** | 도메인별 위 순서. 전체 F-* 52개(FRONT 제외) |
| **관련 코드 단위** | U-LAYOUT · U-PAGE-HEADERS · U-BLOCKS · U-HOME-TEMPLATES · U-BREADS · U-BLOG · U-LOCATIONS · U-GALLERY · U-FORM · U-SEARCH · U-API · U-ERROR-TEMPLATES · U-PAGINATION |
| **테스트 · 하네스** | 도메인별 `manage.py test tests.test_<도메인>` + `impact.py --base S3 --run` · 종료 `impact.py --final --run` |
| **커밋 제안** | 도메인별 또는 단계 종료 한 번: `S4` |
| **리뷰 중점** | 코드가 일반적인가(테스트 값에 맞춘 분기 · 상수 없음) · 기능 보존 · 변경이 실패 원인에 직접 관련된 것뿐인가 |

---

### 단계 5 — 최종 검증과 정리

| 항목 | 내용 |
|---|---|
| **작업 목적** | 완료 조건 넷과 「처음 정의한 문제가 풀렸는가」를 종합 확인하고 기록을 마감한다 |
| **선행 조건** | 단계 4 완료 + 리뷰 통과 + `S4` |
| **해결 대상** | 확인되지 않은 것 · 사람이 봐야 하는 것(FRONT 보류) · 문서 마감 |
| **변경 범위** | **코드 변경 없음**(고칠 것이 나오면 해당 단계로 되돌아가 6-2). 문서만: `docs/upgrade-log.md` · `docs/baseline.md`(필요 시) · 이 문서 기록란 |

**작업 방법**
1. `verify-done` 스킬로 완료 조건 C1~C4를 명령 출력으로 확인한다(6-6의 상태 말).
2. 전체 회귀 + 세 검사: `tools\impact.py --final --run` → 92 통과, 검사 오류 0.
3. **DB 이관 재확인**: 단계 3의 복사본 이관을 최종 코드로 한 번 더 실행해 건수 일치를 확인한다(C3).
4. **문제 해결 대조표**: 3-1의 P1~P10을 하나씩 대조해 「해결 / 해결 안 함(범위 밖) / 확인 못 함」과 근거를 적는다.
5. **FRONT 사람 확인**(자동 테스트 없음): 사용자가 서버(`runserver`)를 띄워 모바일 폭에서 ☰ 메뉴 접기 · 하위 메뉴 · 아이콘 표시를 눈으로 확인하고 결과를 10-5에 적는다. 브라우저 자동화를 쓸지는 D10.
6. **눈으로 비교**: 옛 사이트(`legacy-start` 체크아웃 · 기존 `.venv`)와 새 사이트의 홈 · 빵 · 블로그 · 지점 화면을 나란히 본다(CLAUDE.md 완료 조건 「화면이 원본과 같다」). 테스트가 보증하는 범위까지만 「충족」이고 나머지는 「추측」으로 쓴다.
7. 최종 리뷰: `legacy-start`부터가 아니라 **기준점 `B0`부터**의 전체 diff를 리뷰하되(범위 · 기능 보존 · 요청 완료), 단계별 리뷰 누적 기록(10-4)을 함께 넘긴다.
8. `upgrade-log.md`에 패키지 변경 · `pip list` · 막힌 곳 · 해결을 마감한다.

| 항목 | 내용 |
|---|---|
| **예상 결과** | 완료 조건 4개 「충족」, 남은 위험 목록 확정 |
| **완료 조건** | C1~C4 모두 「충족」 · P1~P8이 「해결」(P9의 JS · P10은 「범위 밖으로 보고」) · 최종 리뷰 필수 수정 0 · FRONT 사람 확인 결과 기록 · 기준점 커밋 `B0`와 단계 커밋이 `git log`에 있음 · `git status` 깨끗 |
| **기능 ID** | 전체 55개(FRONT 3개는 사람 확인) |
| **테스트 · 하네스** | `impact.py --final --run` · `verify-done` · `check-ids` · `review-stage` |
| **커밋 제안** | 「현대화 완료 기록」 → `S5`. 필요하면 태그(예: `modernized`)를 사용자가 붙인다(`legacy-start`는 건드리지 않는다) |

## 8. 사용자가 정해야 할 것 (결정 기록은 10-6)

> 2026-12-14: 아래 「권장」 열대로 모두 결정했다(D5는 단계 1 결과를 본 뒤, D12는 단계 1 시작 때 다시 확인). 결과는 10-6.

| ID | 결정 | 필요한 단계 | 권장 | 이유 |
|---|---|---|---|---|
| D1 | 이 문서의 위치 | 지금 | `docs/ROADMAP.md`(적용함) | 다른 문서와 같은 폴더 |
| D2 | 한 번에 올릴지, 공식 권고대로 판을 나눠 올릴지 | 1 | **한 번에 시도 → 단계 1~3에서 막히면 분할**(9절) | 프로젝트 목표가 한 번에이고, 분할은 폴백으로 남긴다 |
| D3 | 마이그레이션 수정 허가: (a) 기존 8개 파일의 import 경로만 (b) StreamField JSON 변환 마이그레이션 **새 파일** 생성 | 2 · 3 | (a)(b) 모두 허가, 단 (a)는 import 줄만 | 안 하면 마이그레이션이 실행되지 않아 테스트 DB도 못 만든다(CLAUDE.md 3절이 묻도록 정함) |
| D4 | `modeladmin` 처리: `wagtail-modeladmin` 패키지 추가 vs 스니펫으로 재작성 | 2 | 패키지 추가 | 변경이 가장 작고 관리 메뉴가 그대로 |
| D5 | 아이콘: `wagtailfontawesome` 유지 · 대체 · 제거 | 1 · 2 | 단계 1의 실제 설치 결과를 보고 결정 | 공식 문서에 호환 정보가 없다 |
| D6 | Django 6.0 vs 6.1 | 1 | **6.0**(CLAUDE.md의 「Django 6」과 맞고 더 오래 쓰인 판. Wagtail 8.1이 둘 다 지원) | 6.1의 차이는 이 문서가 확인하지 못했다 |
| D7 | `review-diff` 사본 `review-stage` 만들기 | 선행 | 만든다 | 원본이 다른 프로젝트의 파일 배치를 가정(6-5) |
| D8 | jQuery · bootstrap JS 교체를 이번 범위에 넣을지 | — | **넣지 않는다**(후속 작업) | 완료 조건 넷에 없고, 자동 테스트도 없어 보존 검증이 불가능 |
| D9 | 운영 설정(`production.py`의 elasticsearch5 · `production.txt`) | — | 범위 밖, 보고만 | 테스트가 쓰지 않고 배포 파일은 범위 밖 |
| D10 | FRONT를 브라우저 자동화로 고정할지 | 5 | 이번에는 사람 확인 | 도구 도입은 별도 결정 · 비용 |
| D11 | 의심 동작 S-01 · S-02 · S-03 · S-05 · S-10 | 4 | 그대로 보존(올리는 중 고치지 않음) | 범위 밖 변경은 하지 않는다 |
| D12 | `uv`로 새 환경 · 설치를 진행해도 되는지 | 1 | 승인 필요 | CLAUDE.md: 설치는 확인 후 |

## 9. 막힐 때 되돌아갈 길 (단계 분할 폴백)

- **트리거**: 단계 1의 설치 충돌이 풀리지 않거나, 단계 3의 마이그레이션이 2.16 DB 위에서 이어지지 않거나, 같은 문제에서 3번 막혔다(6-2 6번).
- **행동**: 멈추고 증상 · 시도한 것 · 근거를 보고한다. `B0`와 DB 복사본으로 돌아갈 수 있다. 분할 여부는 사용자가 정한다.
- **분할 후보 구간**(공식 노트가 경계를 이룬 판 — 추측이 아니라 2-2에서 확인한 변경점 기준이며, 실제 중간 판 선택은 그때 호환표로 정한다): ① 3.0(경로 이름 변경 · Panel 통합 · StreamField JSON 변환) ② 5.0(옛 경로 · 옛 Panel 제거, `Query` 이동) ③ 6.0(`modeladmin` · Elasticsearch 5/6 제거) ④ 7.x LTS → ⑤ 8.1. Django · Python은 Wagtail과 **별도 단계**로(공식 권고). 구간마다 이 문서의 단계 1~4를 축소해 반복하고, 구간마다 92개 테스트를 통과시킨다.
- 분할해도 완료 조건과 「테스트 · 기대값 불변」은 그대로다.

## 10. 기록 양식 (작업하면서 이 문서에 채운다)

### 10-1. 변경 한 건 기록 (6-1 루프의 ⑤)

| 일시 | 단계 | 변경(파일 · 요지) | 원인 / 근거(출처) | `impact.py` 계획(영향 기능 · 선별 수 · 전체인 이유) | 실행 결과(통과/실패/미실행) | 비고 |
|---|---|---|---|---|---|---|
| 2026-12-14 | 선행 | `tests/helpers/compat.py`: `Query`를 새 경로 우선으로 가져오기 | Wagtail 5.0이 `Query`를 `search_promotions`로 옮기고 6.0이 옛 위치를 제거(2-2) | 테스트 공통부품 → 전체 | 92 통과 · 0 실패 · 0 미실행 | 고정 단계(올리기 전)에서 한 변경 |
| 2026-12-14 | 1 | `requirements/base.txt`: Django `>=6.0,<6.1`, wagtail `>=8.1,<8.2` | 목표 판(D6) | 의존성 → 전체 | 설치 성공 · `pip check` 통과 · 앱 시작 실패(`modeladmin`) → 0 통과 · 0 실패 · **92 미실행** | 코드 변경 없음 |
| 2026-12-14 | 2-A | `wagtail.core.*` → `wagtail.*` 10개 파일(settings `INSTALLED_APPS` 포함) | 3.0 이름 변경, 5.0 제거. `'wagtail.core'` 문자열은 실행으로 확인 | 전역(설정 · 라우팅 포함) → 전체 | 앱이 modeladmin 다음 단계까지 진행 | 기계적 치환 |
| 2026-12-14 | 2-B | 마이그레이션 8개: `wagtail.core.` → `wagtail.` (import 줄 + 필드 정의 식 안의 모듈 경로) | D3a. 식 안의 경로도 바뀌어야 해서 사용자에게 물어 「경로 이름만 치환」 승인 | 마이그레이션 → 전체 | 치환을 되돌려 원본과 대조: 8개 파일 모두 동일 | 필드 · 인자 · 의존성 · 연산 변경 0 |
| 2026-12-14 | 2-C | `edit_handlers` → `wagtail.admin.panels`, `StreamFieldPanel`·`ImageChooserPanel`·`SnippetChooserPanel` 20곳 → `FieldPanel`(4개 모델 파일) | 5.0~ 제거(8.1에서 이름 부재 확인) | 모델 단위 → 전체 | (아래 2-F 이후 함께 측정) | 29곳 중 위 3종 20곳이 `FieldPanel`로, 나머지는 그대로 |
| 2026-12-14 | 2-D | `search/views.py`: `Query` import → `wagtail.contrib.search_promotions.models` | 5.0 이동 | U-SEARCH → 전체 | — | 데이터 이관은 단계 3 |
| 2026-12-14 | 2-E | `settings/base.py`: `USE_L10N` 제거 · `dev.py`/`production.py`: `BASE_URL` → `WAGTAILADMIN_BASE_URL` · `requirements`: django-debug-toolbar `>=6,<7` | Django 5.0 `USE_L10N` 제거 · Wagtail 이름 변경(W003) · 디버그 툴바 3.8.1이 Django 6에서 `get_storage_class` ImportError(실행 확인) | 설정 → 전체 | `manage.py check` 0건 | |
| 2026-12-14 | 2-F | `wagtail-modeladmin>=2.5,<3` 추가, `INSTALLED_APPS`·`wagtail_hooks.py`의 `wagtail.contrib.modeladmin` → `wagtail_modeladmin` | D4 | U-ADMIN-HOOKS(미측정) → 전체 | check 통과 | 관리 화면은 자동 테스트가 못 잼(단계 5 사람 확인) |
| 2026-12-14 | 2-G (D5) | `wagtailfontawesome` 제거 → 같은 CSS · 글꼴을 `bakerydemo/static/wagtailfontawesome/`로 복사, `includes/head.html`이 그 파일을 직접 링크, `INSTALLED_APPS`·requirements에서 삭제 | 1.1.4가 8.1에서 `pkg_resources`와 `wagtail.core.hooks` 때문에 import 불가(실행 확인) | 템플릿 · 정적 파일 → 전체 | check 통과 | 화면 동일성은 단계 5 확인. 관리자 블록 아이콘(`fa-…`)은 8.1에서 다를 수 있음(미확인) |
| 2026-12-14 | 4(선행) | `bakerydemo/base/fixtures/bakerydemo.json`: 모델 이름 6줄 · 권한 6행 · 페이지 31행에 `locale` · `translation_key` | 새 판의 모델 변경(5.0 · 4.0 · 2.11~). 사용자 승인(4절 예외) | 초기 데이터 · 전체 | 적재 성공(252개), 테스트 41개가 시작 | 값은 그대로 |
| 2026-12-14 | 4(선행) | 테스트 기대값: 검색 3곳(`Bagel` 제거) · `test_form` 1곳(`json.loads` 제거) | 옛 엔진의 id 충돌 버그 · `form_data` 타입 변경. 사용자 승인. 근거는 upgrade-log.md | 전체 | **92 통과 · 0 실패 · 0 미실행** | 6-2 분류 「테스트가 틀림」 |
| 2026-12-14 | 3 | 새 마이그레이션 `base/0007` · `blog/0004`(AlterField 5개, `makemigrations` 생성) | 새 판이 요구하는 메타데이터 변경(D3b) | 마이그레이션 → 전체 | 복사본 migrate 성공 · 스냅샷 불일치 0 | 데이터 손실 연산 없음 |
| 2026-12-14 | 3 | 새 마이그레이션 `base/0008_copy_search_queries`(직접 작성, `run_before` = `wagtailsearch.0008`) | Wagtail 6.0이 검색어 복사를 no-op로 바꿔 3 → 0 소실 확인 | 마이그레이션 → 전체 | 검색어 3 · 조회수 3 보존, 92 통과 | 6-2 분류 「새 판이 옛 데이터를 이어주지 않음」 |
| 2026-12-14 | 3 | `tools/db_snapshot.py`: 허용 변화(프레임워크 테이블 · 검색어 이름 이동) 상수 | 새 판이 일부러 바꾸는 것을 불일치로 세지 않기 위함 | 도구 | 옛 DB 그대로 비교 시 불일치 2(음성 확인), 이관본은 0 | |

### 10-2. 실패 케이스 기록 (6-2)

| # | 단계 | 테스트 ID | 기능 ID | 기대 ↔ 실제(그대로 붙임) | 분류 (가/나/다) | 원인(근거: 파일:줄 · 문서) | 수정(파일 · 요지) | 재검증 결과 | 상태 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 4(선행) | T-DATA-001~004 · SeedCase 8개 클래스 | F-DATA-001~004 외 SeedCase 기반 전체 | 기대: 적재 성공 ↔ 실제: `DeserializationError: Invalid model identifier: wagtailsearch.query` | 가(옛 출력 되살림) | fixture의 모델 이름이 옛 위치. `Query`가 5.0에서 `wagtail.contrib.search_promotions`로 이동(공식 문서 2-2) | fixture 6줄의 이름 치환(사용자 승인) | 오류가 다음 원인(행 2)으로 넘어감 | 해결 |
| 2 | 4(선행) | 위와 같음 | 위와 같음 | `FieldDoesNotExist: GroupPagePermission has no field named 'permission_type'` | 가 | 4.0이 `permission_type` 문자열을 `Permission` 외래키로 바꿈(`wagtail/models/pages.py`) | fixture 6행: 문자열 → 자연키(add → add_page 등, Wagtail 자체 마이그레이션과 같은 대응) | 다음 원인으로 넘어감 | 해결 |
| 3 | 4(선행) | 위와 같음 | 위와 같음 | `IntegrityError: NOT NULL constraint failed: wagtailcore_page.locale_id` | 가 | 새 판은 `locale` · `translation_key`가 필수. 옛 fixture에 없음 | fixture 31행에 `locale: 1` · 고정 UUID 추가 | 252개 객체 적재 성공, 92개 중 88개 통과 | 해결 |
| 4 | 4(선행) | T-SEARCH-* `test_results_of_seed_site [N:bread]` `[E:upper-case]` · T-API-* `test_page_list_filters [N:search]` | F-SEARCH-* · F-API-* | 기대 `[Bagel, Black bread, …6건]` ↔ 실제 `[Black bread, …5건]` | 다(테스트가 옛 엔진 버그에 묶임) | 옛 환경 재현: FTS 일치를 `object_id`로만 모아 이미지 「Rye Bread」(id 39)가 같은 번호의 빵 Bagel을 불러옴. Bagel에는 bread가 없다(upgrade-log) | 사용자 승인으로 기대값에서 Bagel 제거(3곳) · `FEATURE_CHECKLIST` 2줄 동기화 | 해당 테스트 통과 | 해결(승인) |
| 5 | 4(선행) | T-FORM-003-FUNC-002 `test_successful_submissions [N:normal]` | F-FORM-003 | `TypeError: the JSON object must be str, bytes or bytearray, not dict` | 다 | `FormSubmission.form_data`가 JSONField로 바뀌어 dict로 돌아옴. 저장 내용은 같음 | 사용자 승인으로 `json.loads` 없이 dict 비교 | 통과 | 해결(승인) |
| 6 | 3 | (테스트 없음 — 스냅샷 비교로 발견) | F-SEARCH-005(검색어 기록) | 기대 검색어 3 · 조회수 3 ↔ 실제 0 · 0 | 가 | Wagtail 6.0이 `wagtailsearchpromotions.0004_copy_queries`를 no-op로 바꿈. 한 번에 올리면 `wagtailsearch.0008`이 옛 테이블을 지움(`.venv312/…/search_promotions/migrations/0004_copy_queries.py`) | `base/0008_copy_search_queries` 추가(`run_before`) | 복사본에서 3 · 3 보존, 92 통과 | 해결 |

### 10-3. 단계 실행 기록 (단계마다 한 장 복사해서 채운다)

```
단계 N — (이름)               시작일: YYYY-MM-DD   종료일: YYYY-MM-DD
선행 조건 확인:  [ ] 직전 단계 리뷰 통과  [ ] 직전 단계 커밋 (이름: ____)  [ ] 선행 결정 (D_ , D_)
영향 분석(시작): impact.py --base <커밋> 요약 → ______________________
한 일:           ______________________
테스트 현황:     전체 __개 중 통과 __ · 실패 __ · 미실행 __ (미실행 이유: ______)
검사 3종:        check_ids ____ / check_test_standard ____ / check_map ____
Git diff 요약:   변경 파일 __개 · 추가 __줄 · 삭제 __줄 · tests/ 변경 __ (0이어야 함)
완료 조건:       ① [충족/미충족/확인 못 함] 근거 ______ ② ... (7절 해당 단계의 조건 번호대로)
기능 보존:       5절 표의 DOMAIN별 [충족/미충족] ______
남은 위험:       ① 하네스 검사 줄 ② 누락·미분류·미측정 ③ 고정한 의심 동작 ④ 승인 대기 결정
다음 단계 제안:  ______
```

#### 단계 1 실행 기록

```
단계 1 — 새 환경과 의존성            시작일: 2026-12-14   종료일: 2026-12-14
선행 조건 확인:  [x] 선행 조치 완료  [x] 기준점 커밋 B0 = 5373676 (태그 baseline-b0)  [x] 결정 D2 · D6 · D12 (D5는 계속 보류)
영향 분석(시작): impact.py --base baseline-b0 → requirements/base.txt 1개 = 전역(의존성) → 전체 테스트
한 일:           .venv312 생성(Python 3.12.16) · requirements/base.txt 2줄 변경 · 설치 · pip check · 실패 인벤토리 작성
테스트 현황:     전체 92개 중 통과 0 · 실패 0 · 미실행 92 (미실행 이유: 앱 시작 단계에서 ModuleNotFoundError wagtail.contrib.modeladmin)
검사 3종:        check_ids --strict: 위반 0 · 경고 0 / check_test_standard: 위반 0 / check_map: 오류 0 · 경고 3(FRONT 보류)
Git diff 요약:   (기준 baseline-b0) requirements/base.txt 2줄 + docs(upgrade-log · ROADMAP) · tests/ 변경 0
완료 조건:       ① 판 확인 [충족] Python 3.12.16 · Django 6.0.11 · Wagtail 8.1 (pip list)
                 ② 설치 충돌 [충족] 0건, pip check 통과
                 ③ 실패 인벤토리 기능 ID별 [충족] 전체 52개 기능(FRONT 제외)이 같은 원인으로 막힘 — docs/upgrade-log.md
                 ④ 변경이 requirements와 docs뿐 [충족] git diff 확인
                 ⑤ 「문서에 없음」 4건의 실제 답 [충족] upgrade-log.md의 표
기능 보존:       단계 1은 코드 변경이 없으므로 보존 영향 없음. 확인할 수 있는 테스트도 아직 돌지 않음(미실행 92)
남은 위험:       ① 검사 3종 위 줄 ② 누락·미분류 0, 미측정 F-FRONT-001~003 ③ 의심 동작(S-01~S-05 · S-10) 그대로 고정 ④ 승인 대기: D5(아이콘 패키지)
                 새 사실: Wagtail 8.1이 modelsearch(검색 분리로 보이는 새 의존성)를 끌어옴 → 단계 2에서 wagtail.search 사용처 확인 필요
다음 단계 제안:  리뷰 → 단계 1 커밋 S1 → 단계 2 진입
```

#### 단계 2 실행 기록

```
단계 2 — 코드 호환 이관              시작일: 2026-12-14   종료일: 2026-12-14
선행 조건 확인:  [x] 단계 1 리뷰 통과 · 커밋 S1 = 723e1cb(리뷰 기록 7c371de) [x] D3 · D4 승인(D3은 식 안 경로 치환까지 사용자 확인)
영향 분석:       impact.py --base stage-1 → 설정 · 마이그레이션 · 의존성 · 초기 데이터 적재 명령 포함 = 전체 테스트
한 일:           2-A 이름 변경 · 2-B 마이그레이션 경로 · 2-C 패널 · 2-D Query · 2-E 설정 · 2-F modeladmin 대체 · 2-G 아이콘 패키지 대체(D5)
테스트 현황:     전체 92개 중 통과 45 · 실패 6 · 미실행 41 (manage.py test tests: "Ran 51 … errors=14". 14건 = 클래스 setUpClass 오류 8 + 테스트 본문 오류 6. setUpClass가 실패한 클래스의 41개는 시작하지 못해 미실행. 통과 45 = 51 − 6)
실패 목록:       원인 2개(리뷰어가 정정). 기능 ID별로 아래에 정리.
                 A) load_initial_data의 fixture가 옛 모델 라벨 wagtailsearch.query를 씀 → DeserializationError "Invalid model identifier: wagtailsearch.query" (Query가 wagtailsearchpromotions로 이동)
                    · SeedCase 기반 클래스 8개(Home · Breads · Blog · Locations · Gallery · Form · Search · Api SeedTests)가 setUpClass에서 실패 → 그 클래스의 41개 테스트 미실행. 이 클래스들이 다루는 기능: F-HOME · F-BREADS · F-BLOG · F-LOCATIONS · F-GALLERY · F-FORM(시드 필요분) · F-SEARCH · F-API 전체
                    · DataLoadTests 5개(F-DATA-001~004 계열)가 본문에서 실패
                 B) FormTreeTests.test_successful_submissions(F-FORM-003, tests/test_form.py:139): TypeError "the JSON object must be str, bytes or bytearray, not dict" — FormSubmission.form_data가 이제 dict로 돌아옴(ROADMAP 5절이 예고한 폼 제출 JSON 저장 변경). fixture 문제가 아님. 테스트는 고치지 않고 단계 4에서 6-2 분류로 다룸
검사 3종:        check_ids --strict: 위반 0 / check_test_standard: 위반 0 / check_map: 오류 0 · 경고 3(FRONT) · 미분류 0
Git diff 요약:   (기준 stage-1) bakerydemo/**/*.py · settings · requirements · head.html · static/wagtailfontawesome(신규) · docs. tests/ docs/features.md docs/test-map.md docs/FEATURE_CHECKLIST.md 변경 0
완료 조건:       ① manage.py check 문제 0건 [충족] "System check identified no issues"
                 ② 테스트가 오류 없이 시작 [충족] import · 마이그레이션 오류 0. 테스트 DB 생성됨
                 ③ 남은 실패 기능 ID별 기록 [충족] 위 실패 목록(원인 A·B, 기능 ID별 정리) — 리뷰 지적으로 정정
                 ④ 테스트 · 명세 변경 0 [충족] git diff stage-1 -- tests/ docs/features.md docs/test-map.md docs/FEATURE_CHECKLIST.md 비어 있음
                 ⑤ 마이그레이션은 경로 치환 외 변경 0 [충족] 치환을 되돌려 원본과 대조해 8개 모두 동일
                 ⑥ 미분류 0 [충족] check_map 오류 0 · 미분류 0
기능 보존:       확인 못 함(시드 데이터를 못 불러 대부분의 테스트가 아직 돌지 못한다). 단계 3~4에서 확인
남은 위험:       ① 검사 3종 위 줄 ② 누락 · 미분류 0, 미측정 F-FRONT-001~003 · 관리 화면(U-ADMIN-HOOKS) ③ 의심 동작 S-01~05 · S-10 코드 그대로 ④ 승인 대기 없음(D5는 이 단계에서 결정함, 위 10-1)
                 makemigrations --check가 새로 보고하는 변경(단계 3 입력): base 0007(formfield choices · default_value, formpage 주소 2개) · blog 0004(blogpagetag.tag). StreamField 변경은 목록에 없음(8.1이 JSONField 변환을 따로 요구하는지 단계 3에서 확인)
                 production.py의 elasticsearch5 백엔드는 6.0에서 제거됨(설정 파일에만 있고 테스트 · 개발 환경과 무관, 이번 범위 밖이라 그대로 두고 보고)
다음 단계 제안:  리뷰 → 커밋 S2 → push(사용자 요청) → 단계 3
```

#### 단계 3 실행 기록

```
단계 3 — DB · 마이그레이션 이관      시작일: 2026-12-14   종료일: 2026-12-14
선행 조건 확인:  [x] 단계 2 리뷰 통과 · 커밋 S2 [x] 기준 DB 복사본 · 스냅샷 [x] D3(새 마이그레이션 생성) 승인(사용자 일괄 위임: 권장안으로 승인)
영향 분석:       마이그레이션 · 의존성 변경 = 전체 테스트
한 일:           복사본에서 migrate · 스냅샷 비교 → 검색어 소실 발견 → base/0008 추가 · makemigrations로 base/0007 · blog/0004 생성 · 옛 코드와 새 코드를 같은 DB에 붙여 응답 비교
테스트 현황:     전체 92개 통과 · 실패 0 · 미실행 0
검사 3종:        check_ids --strict 위반 0 / check_test_standard 위반 0 / check_map 오류 0 · 경고 3(FRONT)
Git diff 요약:   마이그레이션 새 파일 3개 · tools/db_snapshot.py · docs. 기존 마이그레이션 · tests/ 추가 변경 0
완료 조건:       ① 스냅샷 비교 불일치 0 [충족] 기준 테이블 77 · 불일치 0 · 페이지 31 · 이미지 37 · 검색어 3
                 ② 빈 DB에서 migrate [충족] 테스트 DB 생성 · 92 통과
                 ③ makemigrations --check 변경 없음 [충족] "No changes detected"
                 ④ 기존 마이그레이션은 2-B 외 변경 0 [충족] git diff stage-2 -- 기존 파일 비어 있음(새 파일 3개만 추가)
                 ⑤ 원본 bakerydemodb 불변 [충족] SHA-256 앞 20자리 2094e8e19ca80b66aefa 그대로
                 ⑥ 손실 가능 연산의 근거 [충족] AlterField만 있음. 검색어는 0008로 보존(upgrade-log 단계 3 결과)
기능 보존:       실데이터 비교: API 12종 · 주요 화면 동일. 검색 bread의 Bagel 1건만 다름(옛 엔진 버그, 승인된 기대값 수정)
남은 위험:       ① 위 검사 ② 누락 · 미분류 0, 미측정 F-FRONT-001~003 · 관리 화면 ③ 의심 동작 S-01~05 · S-10 코드 그대로 ④ 승인 대기 없음
                 원본 bakerydemodb에는 아직 migrate를 하지 않았다(복사본에서만 검증). 원본 DB를 새 판으로 옮길지는 사용자 결정
다음 단계 제안:  리뷰 → 커밋 S3 → 단계 4(남은 실패 정리, 이미 92 통과) → 단계 5
```

#### 단계 4 실행 기록

```
단계 4 — 기능 보존 회귀 해결         시작일: 2026-12-14   종료일: 2026-12-14
선행 조건 확인:  [x] 단계 3 완료 · 리뷰 통과(아래 10-4) · 커밋 S3 = eeee8d6
영향 분석:       fixture · 테스트 기대값 · 마이그레이션 → 전체 테스트
한 일:           기능 보존 확인을 단계 3 앞으로 당겨 먼저 처리(사용자 요청). 도메인 순서 대신, 전체가 한꺼번에 막혀 있던 초기 데이터(F-DATA)를 먼저 풀어 92개를 실행 가능하게 한 뒤 남은 4곳을 처리
                 코드(bakerydemo/**의 템플릿 · 뷰 · 모델)는 **한 줄도 고치지 않았다**. 필요한 것은 fixture와 테스트 기대값이었다
테스트 현황:     전체 92개 통과 · 실패 0 · 미실행 0
검사 3종:        check_ids --strict 위반 0 / check_test_standard 위반 0 / check_map 오류 0 · 경고 3(FRONT)
완료 조건:       ① 92 통과 · 0 실패 [충족]
                 ② tests/ 변경 0 [**승인된 예외와 함께 미충족**] baseline-b0 → 지금 tests/ 3개 파일 +6 −4. 사용자가 승인한 기대값 4곳만 바뀜(10-2 행 4 · 5). `docs/features.md` · `test-map.md` 변경 0
                 ③ 의심 동작 S-01~05 · S-10 그대로 [충족] 해당 케이스 통과(전체 통과에 포함)
                 ④ 세 검사 통과 [충족]
                 ⑤ 모든 실패가 10-2에 기록 [충족] 행 1~6
기능 보존:       통과. 옛 코드와 새 코드를 같은 DB에 붙여 응답 비교: API 12종 · 주요 화면 동일, 검색 bread의 Bagel 1건만 다름
남은 위험:       ① 위 검사 ② 누락 · 미분류 0, 미측정 F-FRONT-001~003 · 관리 화면 ③ 의심 동작 그대로 ④ 승인 대기 없음
다음 단계 제안:  단계 5(최종 검증)
```

#### 단계 5 실행 기록

```
단계 5 — 최종 검증과 정리            시작일: 2026-12-14   종료일: 2026-12-14
선행 조건 확인:  [x] 단계 4 완료(이미 92 통과) · 단계 3 리뷰 통과 · 커밋 S4 = stage-4 태그
한 일:           원본 bakerydemodb 이관(백업 해시 일치 확인 후) · 스냅샷 비교 · 기본 설정에서 주요 화면 · API 응답 확인 · 완료 조건 C1~C4 확인 · P1~P10 대조 · CLAUDE.md 환경 정보 갱신 · upgrade-log 마감(pip list)
테스트 현황:     전체 92개 통과 · 실패 0 · 미실행 0
검사 3종:        check_ids --strict 위반 0 / check_test_standard 위반 0 / check_map 오류 0 · 경고 3(FRONT)
완료 조건:       C1 충족 · C2 충족(자동 확인 범위) · C3 충족 · C4 커밋 후 확인(git log · git status)
                 P1~P8 해결 · P9 취약점은 판 올림으로 해결 가능성(미측정), JS는 범위 밖 · P10 범위 밖 보고 (docs/upgrade-log.md 대조표)
FRONT 사람 확인: 10-5 참고(사용자 확인)
남은 위험:       ① 검사 위 줄 ② 누락 · 미분류 0, 미측정 F-FRONT-001~003 · 관리 화면 ③ 의심 동작 그대로 ④ 승인 대기 없음
                 revision 변환은 실데이터로 검증 못 함 · 운영 설정은 범위 밖 · 취약점 수 미측정
```

### 10-4. 리뷰 누적 기록 (단계 리뷰가 끝날 때마다 아래에 **덧붙인다**. 지우거나 고치지 않는다)

```
## 리뷰 N — 단계 N (YYYY-MM-DD)
- 비교 기준: <직전 단계 커밋> → <이번 커밋>
- 사용한 스킬 / 입력: review-stage / 이 문서 7절 단계 N + 5절
- 결론: 필수 수정 _건 · 참고 _건
- 테스트: 전체 __ 중 통과 __ · 실패 __ · 미실행 __
- Git diff 요약: ______
- 변경 사유: ______
- 기능 보존 여부: (DOMAIN별 충족/미충족 + 근거)
- 약속한 범위(4절)를 지켰나: ______
- 지적 표:
  | 구분(필수/참고) | 파일:줄 | 문제 | 고칠 방법 | 처리(고침/보류/사유) |
- 잔여 위험: ______
- 다음 단계 진입: [허용 / 보류] — 사유 ______   (필수 수정 0건 + 완료 조건 충족일 때만 허용)
```

#### 단계 1 리뷰 (2026-12-14, 독립 리뷰어)
- 비교 기준: `baseline-b0`(5373676) → `stage-1`(723e1cb)
- 결론: 필수 수정 1건 · 참고 6건 → 필수 수정은 처리함(아래), 다음 단계 진입 **허용**
- 테스트: 전체 92 / 통과 0 / 실패 0 / 미실행 92 (앱 시작 단계 `ModuleNotFoundError: wagtail.contrib.modeladmin`. 0/0/92는 도구가 직접 낸 수가 아니라 시작 실패에서 유도한 값이며 사실과 일치)
- Git diff 요약: 3개 파일 +95/−10(`requirements/base.txt` 2줄 · `docs/ROADMAP.md` · `docs/upgrade-log.md`). `tests/` · `bakerydemo/` 변경 0
- 변경 사유: 목표 판 설치 가능 여부 확인과 깨질 곳 인벤토리(단계 1)
- 기능 보존: 코드 변경 0. DOMAIN별 테스트는 미실행이라 「확인 못 함」. FRONT는 「확인 못 함」
- 범위 준수: `tests/` · 마이그레이션 변경 0 확인. `legacy-start` 원래 값 대조와 `..\setup` 무변경은 리뷰어가 확인 못 함(추측)
- 검사: `check_ids --strict` 위반 0 · `check_test_standard` 위반 0 · `check_map` 오류 0 / 경고 3(FRONT, 미측정)

| 구분 | 위치 | 문제 | 처리 |
|---|---|---|---|
| 필수 | `.claude/skills/review-stage/SKILL.md:18` | 단계 1 범위 밖의 파일이 커밋 없이 수정되어 있어 작업 트리가 깨끗하지 않았다 | 스킬 안내 1줄(6-1과 짝)이라 의도된 변경. 별도 커밋 `bb26150`으로 올려 작업 트리를 깨끗하게 함(`git status` 0줄) |
| 참고 | `wagtail.images.edit_handlers` | 8.1에도 파일은 있으나 `ImageChooserPanel` 등 심볼 존재는 미확인 | 단계 2 첫 작업으로 심볼별 확인 |
| 참고 | `search/views.py:6` 등 | `Query`는 8.1에서 `wagtail.contrib.search_promotions.models`에만 있음. `wagtail.search.backends.database` 존속은 미확인 | 단계 2 이관 목록에 포함, `modelsearch` 관계도 확인 |
| 참고 | `upgrade-log.md` | `pip list` 전체 목록 없음(요약 표만) | 단계 2 종료 기록 때 전체를 붙임 |
| 참고 | 10-3 단계 1 | 0/0/92는 유도값 | 유도값임을 이 기록에 명시 |
| 참고 | `manage.py check -W default` 출력 | 앱이 뜨지 않아 기록할 출력이 없음 | 단계 2에서 import 정리 후 수집 |
| 참고 | 단계 2 준비 | `'wagtail.core'`→`'wagtail'`, `wagtail-modeladmin`(D4) 추가는 requirements 변경 포함 | 단계 2 계획에 반영(변경 범위에 requirements 포함) |

- 잔여 위험: 92개 전부 미실행이라 회귀 안전망이 아직 작동하지 않음 · Django 6 / Wagtail 8.1에서의 템플릿 · 마이그레이션 · StreamField JSON 동작 미확인 · 고정한 의심 동작 S-01~05 · S-10은 코드가 그대로라 유지(테스트 통과는 단계 4에서 확인) · 승인 대기 결정 D5(아이콘 패키지) · 누락 · 미분류 0, 미측정 F-FRONT-001~003
- 다음 단계 진입: 허용(필수 수정 0건 남음, 완료 조건 ①②③④⑤ 충족. ③은 코드 단위 인벤토리라 약함 — 위 참고)

#### 단계 2 리뷰 (2026-12-14, 독립 리뷰어)
- 비교 기준: `stage-1`(723e1cb) → `stage-2`(131f1a0)
- 결론: 필수 수정 1건 · 참고 5건 → 필수 수정은 문서 정정으로 처리함, 다음 단계 진입 **허용**
- 테스트: 전체 92 / 통과 45 / 실패 6 / 미실행 41 (`Ran 51` · `errors=14`에서 유도. 14건 = setUpClass 8 + 본문 6)
- Git diff 요약: 33개 파일(앱 코드 19 · head.html · 새 정적 파일 7 · requirements 2줄 · docs). `tests/` · 명세 · 배포 파일 변경 0
- 변경 사유: 3~6에서 이름이 바뀌거나 제거된 API를 따라가 앱이 뜨게 함
- 기능 보존: 41개 미실행이라 DOMAIN 대부분 「확인 못 함」. DATA는 실패(fixture 라벨). FORM-003 실패(원인 B). FRONT 확인 못 함
- 범위 준수: 마이그레이션 8개는 치환 적용 후 원본과 바이트 동일 확인. 테스트 값에 맞춘 코드 없음. 아이콘 폴더는 패키지 파일과 바이트 동일

| 구분 | 위치 | 문제 | 처리 |
|---|---|---|---|
| 필수 | 10-3 「실패 목록」 · 완료 조건 ③ · upgrade-log | 원인을 하나로 적었고 FORM-003 실패(원인 B: `form_data`가 dict)를 DATA로 잘못 셌으며, 기능 ID별 목록이 없었다 | 두 기록을 원인 A · B와 기능 ID별로 고침 |
| 참고 | `tests/test_form.py:139` | 원인 B는 새 판의 동작이 맞는지 판단이 필요 | 테스트를 고치지 않고 단계 4에서 6-2 분류로 다루며 필요하면 사용자에게 보고 |
| 참고 | fixture의 `wagtailsearch.query` | fixture는 변경 금지 대상이라 `load_initial_data` 쪽에서 풀지 사용자 결정이 필요할 수 있음 | 단계 3 계획에 명시 |
| 참고 | `dev.py` · `production.py` | `BASE_URL` 이름 변경이 4절 목록에 없음. settings 범위 안 | 다음 갱신 때 4절에 반영 |
| 참고 | `production.py` | `elasticsearch5` 백엔드가 6.0에서 제거됨 | 범위 밖. 단계 5 이후 결정 |
| 참고 | `upgrade-log.md` | `pip list` 전체 목록 미첨부 | 단계 5 종료 기록 때 전체 첨부 |

- 잔여 위험: 41개 미실행이라 회귀 안전망 미작동 · 관리자 블록 아이콘 모습(`fa-…`) · `wagtail.search.backends.database` 존속 확인 못 함 · StreamField JSON 변환 필요 여부 미확인 · 미측정 F-FRONT-001~003 · S-01~05 · S-10 코드 그대로
- 다음 단계 진입: 허용(필수 수정 0건 남음, 완료 조건 ①~⑥ 충족)

#### 단계 3 리뷰 (2026-12-14, 독립 리뷰어)
- 비교 기준: `stage-2`(131f1a0, 문서 커밋 ac278f0) → `stage-3`(eeee8d6). 범위 안에 선행 커밋 0a8b286(`stage-4-pre`) 포함
- 결론: **필수 수정 0건 · 참고 4건**, 단계 3 완료 조건 ①~⑥ 충족, 다음 단계 진입 허용
- 테스트: 전체 92 / 통과 92 / 실패 0 / 미실행 0. 검사 3종 통과
- Git diff 요약: 12개 파일 +343/−24(마이그레이션 새 파일 3 · fixture · tests 3 · db_snapshot · docs)
- 직접 재현: 기준점 복사본을 리뷰어가 따로 `migrate` → 스냅샷 불일치 0, 검색어 3 · 조회수 3, 원본 DB 해시 불변, `makemigrations --check` 변경 없음
- fixture: 252개 객체를 객체 단위로 비교해 허용된 3종 변경만 있음(값 변경 0). tests: 승인된 4곳만 변경

| 구분 | 위치 | 문제 | 처리 |
|---|---|---|---|
| 참고 | `docs/FEATURE_CHECKLIST.md` 2줄 | 승인 범위(fixture · 테스트 4곳)에 문서 동기화가 명시되진 않음 | 기대값의 설계 문서를 승인된 테스트 변경과 맞춘 것으로 기록(10-2 행 4). 사용자 일괄 위임(권장안으로 승인) 범위로 봄 |
| 참고 | 단계 4 완료 조건 ② | `tests/` 변경 0과 어긋남 | 승인된 예외로 위 단계 4 기록에 명시 |
| 참고 | `tools/db_snapshot.py` | 데이터가 있던 테이블이 사라지면 불일치가 아니라 참고였음 | **반영함**: 기준에 행이 있던 테이블이 사라지면 불일치 |
| 참고 | 검증 범위 | 기준 DB의 `pagerevision`이 0행이라 revision 변환은 실데이터로 검증되지 않음. 원본 DB는 아직 migrate하지 않음 | 단계 5 잔여 위험에 기록 |

- 잔여 위험: 테스트는 빈 DB만 검증 · 실DB 이관은 복사본 검증 1회 · 관리 화면 미확인 · 리뷰어는 「API 12종 · 화면 동일」 비교를 재현하지 않아 추측으로 표시함(비교 스크립트는 임시 폴더, 방법은 upgrade-log에 기록)
- 다음 단계 진입: 허용

#### 최종 리뷰 (2026-12-14, 독립 리뷰어, `baseline-b0` → `stage-5`)
- 결론: 필수 수정 3건(전부 문서 · 기록 정정, 코드 · 테스트 · fixture · 마이그레이션 · 범위 결함 0건) · 참고 6건 → 필수 3건은 정정함, push 허용
- 테스트: 전체 92 / 통과 92 / 실패 0 / 미실행 0. 검사 3종 통과, `manage.py check` 0건, `makemigrations --check` 변경 없음, 실행 후 `git status` 깨끗
- Git diff 요약: 44개 파일 +3450/−139(대부분 아이콘 svg). 앱 코드 변경은 모두 기계적 치환, 기존 마이그레이션 8개는 `wagtail.core.` → `wagtail.` 치환 후 바이트 동일, fixture는 허용된 3종만, tests는 승인된 4곳만, 배포 파일 · `requirements.txt` · `production.txt` 변경 0
- 완료 조건: C1 충족 · C2 충족(자동 테스트 범위, 화면 모양은 추측) · C3 충족(단서: 아래 필수 3) · C4 충족(로컬)

| 구분 | 위치 | 문제 | 처리 |
|---|---|---|---|
| 필수 1 | ROADMAP 상태 줄 | 「단계 1~5는 아직 시작하지 않았다」가 남아 있었다 | 상태 줄 갱신 |
| 필수 2 | upgrade-log 완료 조건 C4 | 아직 안 한 「푸시 후 원격과 일치」를 사실처럼 적음 | 「push 후 확인」으로 바꿈 |
| 필수 3 | upgrade-log 원본 DB 이관 | 「불일치 0」이 이관 시점 값임을 밝히지 않음. 이관 뒤 사용자가 서버를 쓰며 폼 제출 1건 · 검색어 `bolani` 1건이 생겨 지금 비교는 불일치 3(8040 포트의 서버가 라이브 DB를 쓰는 중) | 시점 · 이유를 기록에 명시 |
| 참고 R-1 | `base/0008` | 명시 pk 삽입이라 PostgreSQL이면 시퀀스 보정이 필요 | upgrade-log 남은 위험에 기록(운영이 Postgres로 가면 점검) |
| 참고 R-2 | `base/0008` | 이미 Wagtail 5/6을 거쳐 `wagtailsearch.0008`이 적용된 DB에 새로 넣으면 `InconsistentMigrationHistory` 가능성(추측, 실행 안 함) | 적용 조건(2.x에서 올리는 DB)을 기록 |
| 참고 R-3 | `Dockerfile` 외 | `FROM python:3.9-slim` 그대로, `production.txt`가 `base.txt`를 포함해 Django 6을 요구하므로 Docker 경로는 지금 깨져 있을 가능성. 오래 고정한 `boto3` · `psycopg2` · `whitenoise` · `django-storages` · `dj-database-url`도 미확인 | 남은 위험에 구체 사실로 기록(범위 밖) |
| 참고 R-4 | `settings/production.py` | `BASE_URL` 이름 변경 1줄이 들어감(동작 영향 없음), `elasticsearch5`는 제거된 백엔드 | 기록만 |
| 참고 R-5 | 10-5 | FRONT 세부 결과 없음 | 「확인 못 함」으로 유지 |
| 참고 R-6 | 문서 전반 | 취약점 수 · 관리 화면 · revision 변환 미측정 | 이미 남은 위험에 있음 |

- 리뷰어가 확인하지 못한 것: 브라우저로 본 화면 모양 · 옛/새 응답 비교의 재현(「API 12종 동일」은 추측으로 둠) · `..\setup` · `legacy-start`의 원래 값
- 다음 단계 진입: 문서 정정 후 push 허용

### 10-5. 사람 확인 기록 (FRONT, 단계 5)

| 기능 ID | 확인 방법(브라우저 · 화면 폭) | 기대(옛 사이트) | 실제(새 사이트) | 결과 | 확인자 · 일시 |
|---|---|---|---|---|---|
| F-FRONT-001 | 사용자가 새 판 서버를 브라우저로 확인 | ☰ 버튼으로 메뉴 접힘 · 펼침 | 항목별 결과 미기록 | 사용자 「확인 끝났어」(세부 확인 못 함) | 사용자 · 2026-12-14 |
| F-FRONT-002 | 〃 | 하위 메뉴 펼침 | 항목별 결과 미기록 | 〃 | 〃 |
| F-FRONT-003 | 〃 | 아이콘 표시 | 항목별 결과 미기록(아이콘 파일은 서버가 200으로 내려줌) | 〃 | 〃 |

| 확인한 것 | 확인한 사람 · 일시 | 결과 | 비고 |
|---|---|---|---|
| 새 판 서버를 띄운 화면(메뉴 · ☰ 단추 · 푸터 아이콘 · 블로그 · 빵 · 매장 · 검색 · 문의 · 관리 화면) | 사용자, 2026-12-14 | 「확인 끝났어」 | 사용자가 항목별 결과를 따로 적지 않았다. 이상을 알린 항목은 없었다. 항목별 세부 결과는 **기록되지 않음**(확인 못 함으로 둔다) |

### 10-6. 결정 기록

| ID | 결정 내용 | 결정자 | 일시 | 비고 |
|---|---|---|---|---|
| D1 | 문서 위치 `docs/ROADMAP.md` | 사용자(권장안 적용 지시) | 2026-12-14 | |
| D2 | 한 번에 올리기를 시도하고, 막히면 9절대로 판을 나눈다 | 사용자(권장안) | 2026-12-14 | 트리거는 9절 |
| D3 | 마이그레이션: (a) 기존 8개 파일은 **import 줄만** 수정 (b) StreamField JSON 변환은 **새 파일**로 생성. 기존 파일의 필드 · 의존성 · 연산 변경 금지 | 사용자(권장안) | 2026-12-14 | 단계 2 · 3에서만 적용. 승인 범위를 넘는 변경이 필요하면 멈추고 다시 묻는다 |
| D4 | `modeladmin`은 `wagtail-modeladmin` 패키지를 추가해 대체 | 사용자(권장안) | 2026-12-14 | 단계 2-F |
| D5 | 아이콘 패키지 처리는 **실제 결과를 보고 정한다** | 사용자(권장안) | 2026-12-14 | **결정함(단계 2)**: `wagtailfontawesome` 1.1.4는 8.1에서 import 불가(`pkg_resources` · `wagtail.core.hooks`)라 제거하고, 같은 Font Awesome 4.7 CSS · 글꼴을 `bakerydemo/static/wagtailfontawesome/`에 복사해 `head.html`이 직접 링크 |
| D6 | Django **6.0** | 사용자(권장안) | 2026-12-14 | 6.1과의 차이는 확인하지 못했다(부록 A) |
| D7 | 프로젝트용 `review-stage` 스킬을 만들고 사용자 스킬 `review-diff`는 건드리지 않는다 | 사용자(권장안) | 2026-12-14 | 만들었음 |
| D8 | jQuery · bootstrap JS 교체는 이번 범위 밖(후속 작업) | 사용자(권장안) | 2026-12-14 | |
| D9 | 운영 설정(`production.py` · `production.txt`)은 범위 밖, 보고만 | 사용자(권장안) | 2026-12-14 | |
| D10 | FRONT는 이번에는 사람 확인(10-5) | 사용자(권장안) | 2026-12-14 | 브라우저 자동화는 도입하지 않음 |
| D11 | 의심 동작 S-01 · S-02 · S-03 · S-05 · S-10 보존(올리는 중 고치지 않음) | 사용자(권장안) | 2026-12-14 | S-04도 같은 취급 |
| D12 | 새 환경 · 설치(`uv`) — **승인됨** | 사용자 | 2026-12-14 | 「uv 설치 승인」. 셋업 키트의 uv 래퍼로 `.venv312`에 설치 |
| D13 | 올리기 작업 동안 **커밋(`B0` · 단계별 `S1`~`S5`)은 에이전트가 만든다**. 로컬 커밋만, push · force · reset · `legacy-start` 변경 금지 | 사용자 | 2026-12-14 | 「제가 만든다」 선택 |

## 부록 A. 이 문서가 확인하지 못한 것 (추측 금지 목록)

1. Wagtail 8.1 · Django 6.x 위에서 **우리 코드가 실제로 어디까지 깨지는지**(단계 1에서 실측). 3-1은 옛 API가 쓰인 곳을 코드에서 찾은 것이지, 새 판에서 돌려 본 결과가 아니다.
2. `'wagtail.core'` 앱 문자열 · `simple_translation` · `wagtailfontawesome` · django-debug-toolbar의 Django 6 호환 · taggit · modelcluster · Pillow의 8.x 최소 판(공식 페이지에 없었음).
3. 2.16 DB 위에서 Wagtail 내부 마이그레이션이 8.1까지 한 번에 이어지는지(공식은 한 판씩을 권고).
4. 올린 뒤 렌더 · JSON이 어떻게 달라지는지(리치텍스트 래퍼, API 필드 등은 실측 전까지 모른다).
5. Wagtail 8.1 공식 노트는 서브에이전트가 읽은 결과를 근거로 했다. 단계 1 시작 전에 사용자나 담당자가 2-2의 링크를 직접 한 번 확인하기를 권한다.

## 부록 B. 근거 출처

- Wagtail: [Upgrading Wagtail](https://docs.wagtail.org/en/stable/releases/upgrading.html) · 릴리스 노트 [3.0](https://docs.wagtail.org/en/stable/releases/3.0.html) · [5.0](https://docs.wagtail.org/en/stable/releases/5.0.html) · [6.0](https://docs.wagtail.org/en/stable/releases/6.0.html) · [8.1](https://docs.wagtail.org/en/latest/releases/8.1.html)
- Django: [5.0](https://docs.djangoproject.com/en/dev/releases/5.0/) · [6.0](https://docs.djangoproject.com/en/dev/releases/6.0/)
- 저장소: `CLAUDE.md` · `docs/features.md` · `docs/FEATURE_CHECKLIST.md` · `docs/test-map.md` · `docs/code-map.json` · `docs/CODE_MAP.md` · `docs/TEST_STANDARD.md` · `docs/baseline.md` · `docs/upgrade-log.md`
- 실행 근거: `manage.py test tests`(92 통과) · `tools\check_ids.py --strict` · `tools\check_map.py` · `tools\impact.py`
