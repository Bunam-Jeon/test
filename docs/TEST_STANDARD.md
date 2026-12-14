# 테스트 구축 표준 (Fixture · Factory · Parameterized)

- 목적: 특성화 테스트를 만들고 늘릴 때 모두가 따르는 Fixture · Factory · Parameterized 표준과 재사용 원칙을 정한다
- 작성일: 2026-12-14
- 상태: 초안 — 사용자 승인 전. 검증은 `tools/check_test_standard.py`가 한다

## 1. 실행기 결정

| 항목 | 결정 | 이유 |
|---|---|---|
| 실행기 | Django 기본 실행기: `.venv\Scripts\python.exe manage.py test tests` | 설치할 것이 없고, 올린 뒤에도 같은 명령이 돈다(pytest는 `.venv`에 없고 설치에 확인이 필요하다) |
| 테스트 기반 | `django.test.TestCase`를 `tests/fixtures.py`의 클래스가 감싼다 | 클래스마다 트랜잭션으로 되돌려 서로 영향이 없다 |
| 기능 연결 | `@feature("F-…")` 데코레이터(`tests/helpers/features.py`)와 바로 위 주석의 테스트 ID | `tools/check_ids.py`가 읽는다 |
| 선별 실행 | `manage.py test tests.test_<도메인>` | 변경 중에는 영향받는 도메인 파일만, 최종 통합에서만 `tests` 전체 |

## 2. 규칙 1 — Fixture · Factory · Parameterized 표준 요약

1. 환경 준비 · 정리는 **Fixture 클래스를 상속**해서 한다 (3절).
2. 테스트 데이터는 **Factory 함수**로만 만든다 (4절). 테스트 파일에서 모델을 직접 만들지 않는다.
3. 같은 기능의 케이스 추가는 **`Case` 표 + `run_cases`**로 한다 (5절). 케이스를 늘릴 때는 표에 한 줄만 더한다.
4. 구현에 기대지 않고 **HTTP 응답 · 렌더된 HTML · API JSON · DB 행 수**로 검증한다.
5. 새로 만들기 전에 **있는 것부터 찾는다** (6절).

## 3. 규칙 2 — Fixture (독립성 · 재현성)

| 이름 | 클래스 · 함수 | 쓰임 | 독립성 · 재현성 |
|---|---|---|---|
| FX-ENV | `BaseCase` (`tests/fixtures.py`), `tests/env.py` | 모든 테스트의 바탕 | 임시 미디어 폴더, 요청 로그 낮춤, 캐시 · 메일함 비움 |
| FX-CLIENT | `BaseCase.client`, `BaseCase.get()` | 로그인하지 않은 방문자 | 테스트마다 새 클라이언트 |
| FX-TREE | `TreeCase` | 빈 뼈대 사이트(홈 · 빵 · 블로그 · 지점 · 갤러리 · 폼 · 소개)에 필요한 것만 더한다. **상태를 바꾸는 테스트용** | 클래스마다 한 번 만들고 클래스가 끝나면 되돌린다 |
| FX-SEED | `SeedCase` | 실제 초기 데이터(`load_initial_data`) 전체. **읽기 전용** | 클래스마다 한 번 적재, 테스트에서 바꾸지 않는다 |
| FX-EMPTY | `EmptyCase` | 마이그레이션 직후 빈 DB (초기 데이터 적재 자체를 시험할 때) | |
| FX-CLOCK | `frozen_now(y, m, d, hh, mm, ss)` (`tests/helpers/features.py`) | 현재 시각에 기대는 기능(영업 중 표시) | 시각을 고정한다. 실제 시계에 기대지 않는다 |
| FX-MAIL | `django.core.mail.outbox` (`BaseCase.setUp`이 비운다) | 보낸 메일 확인 | 테스트마다 비운 상태 |

독립성 규칙
- 테스트는 실행 순서에 기대지 않는다. 한 테스트가 만든 것은 다음 테스트가 보지 못한다.
- `SeedCase`의 테스트는 데이터를 바꾸지 않는다(바꿔야 하면 `TreeCase`).
- 케이스 표의 각 줄은 `run_cases`가 줄마다 되돌린다(세이브포인트).

재현성 규칙
- 실제 시각 · 난수 · 네트워크 · `sleep`을 쓰지 않는다.
- 파일은 임시 폴더에만 쓴다. 저장소의 `media`는 건드리지 않는다.
- 어떤 폴더에서 돌려도 같다(`tests/env.py`가 저장소 루트로 옮긴다 — 의심 S-08).

## 4. 규칙 3 — Factory (중앙화 · 기본값 · 덮어쓰기 · 의존)

모든 Factory는 `tests/factories.py` 한 파일에 있다.

| 이름 | 함수 | 기본값 · 의존 |
|---|---|---|
| FA-TREE | `build_tree()` | 사이트 · 홈 · 하위 페이지 한 벌. 다른 Factory의 부모가 된다 |
| FA-IMAGE | `make_image`, `make_collection`, `make_collection_images` | 이미지 파일은 작은 그림을 만들어 쓴다 |
| FA-PERSON | `make_person` | 저자 |
| FA-BLOCK | `paragraph` `heading` `quote` `image_block` `embed` `stream` | 본문(StreamField) 조각 |
| FA-PAGE | `make_standard` `make_bread` `make_blog` `make_location` | 부모를 첫 인자로 받고, 제목 · 날짜는 기본값을 채운다 |
| FA-HOURS | `make_hours`, `DEFAULT_WEEK` | 지점 영업시간 줄 |
| FA-FORM | `configure_form`, `DEFAULT_FORM_FIELDS`, `VALID_FORM_POST` | 폼 항목과 올바른 입력값 |
| FA-OP | `update_page` `unpublish` `schedule_go_live` `set_expiry` `restrict_with_password` `set_menu` `configure_*` `reindex` `force_lat_long` | 이미 있는 페이지를 바꾸는 동작 |

규칙
- 인자는 모두 기본값이 있다. 테스트는 **그 테스트에 의미 있는 값만** 덮어쓴다(예: `make_blog(parent, "T", tags=["x"])`).
- 의존 데이터(원산지 · 종류 · 재료 · 컬렉션)는 Factory가 `get_or_create`로 만든다. 같은 값을 두 번 만들지 않는다.
- 부모 페이지는 인자로 받는다. Factory가 알아서 전역 부모를 찾지 않는다.
- 값을 바꿀 때는 `update_page`처럼 **다시 읽은 뒤** 저장한다(낡은 값으로 덮어쓰지 않는다).
- 테스트 파일에서 `Model.objects.create` · `add_child`를 직접 부르지 않는다.

## 5. 규칙 4 — Parameterized (일관된 구조 · 일관된 ID)

케이스 구조는 `tests/helpers/cases.py`의 `Case` 하나뿐이다.

| 칸 | 뜻 |
|---|---|
| `name` | 한 테스트 안에서 고유한 이름. 실패 출력에 그대로 나온다 |
| `kind` | `N` 정상 · `B-` `B` `B+` 경계(아래 · 경계 · 위) · `E` 예외 · `M` 누락 · `S` 상태(권한 · 게시 여부 등) |
| `given` | 입력 데이터 (dict) |
| `expect` | 기대 결과 (dict) |
| `why` | 이 케이스가 왜 있는지 한 줄 |
| `suspect` | 기존 버그가 의심되는 동작을 지금 그대로 고정한 케이스에만 `S-nn` (docs/FEATURE_CHECKLIST.md의 의심 목록) |

실행은 `run_cases(self, cases, body)`다. `body(case)`가 Given-When-Then을 한 번 수행한다. 줄마다 `subTest`로 나뉘어, 한 줄이 실패해도 나머지가 돈다. 실패 이름은 `[종류:이름 (의심 S-nn)]`로 나와 어느 케이스인지 바로 안다.

테스트 ID
- 함수 하나가 한 ID를 가진다: `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`. 케이스 표의 줄은 따로 ID를 받지 않고 `name`으로 구분한다.
- 같은 기능에 케이스를 더할 때: 표에 한 줄만 더한다(ID가 늘지 않는다). 새 **관점**(정합성 등)이 필요할 때만 새 함수와 새 ID를 만든다.
- 삭제된 ID는 다시 쓰지 않는다(CLAUDE.md 4-3).

## 6. 규칙 5 — 재사용 우선 · 위반 검토

새 테스트를 쓰기 전에
1. `tests/factories.py`에 같은 데이터를 만드는 함수가 있는가 → 있으면 쓴다. 약간 다르면 **인자를 더한다**(새 함수를 만들지 않는다).
2. `tests/helpers/`에 같은 검증이 있는가(`html.py`의 `texts` · `menu_items` · `breadcrumb` · `hero`, `site.py`의 `sitemap_count` · `api_total` · `visibility`) → 쓴다.
3. 두 테스트 파일에서 같은 보조 함수가 필요하면 `tests/helpers/`로 올린다.

하네스 검사 (`tools/check_test_standard.py`) — 전체 회귀 전에 `tools/check_ids.py`와 함께 통과해야 한다

| 검사 | 막는 것 |
|---|---|
| 상속 | 테스트 클래스가 `BaseCase · TreeCase · SeedCase · EmptyCase`를 상속하지 않음 |
| 직접 생성 | 테스트 파일에서 `.objects.create` · `.add_child` · `.bulk_create` 직접 호출 |
| 가져오기 | `wagtail.core` · `wagtail.models` 가져오기가 `tests/helpers/compat.py` 밖에 있음 |
| 중복 구현 | `tests/` 안에서 같은 이름의 모듈 수준 함수가 두 번 정의됨 |
| 금지 호출 | `sleep` · 네트워크(`requests` · `urllib` · `socket`) 사용 |
| 케이스 표 | `Case(...)`를 만들었는데 `run_cases`를 부르지 않는 테스트 파일 |

표준 위반이나 중복 구현이 보이면 리뷰에서 고치도록 한다(스킬 `review-diff`의 범위에도 넣는다).

## 7. 테스트를 하나 더하려면

1. `docs/features.md`에 기능 ID가 있는지 본다(없으면 먼저 더한다).
2. 알맞은 Fixture를 고른다(읽기만 하면 `SeedCase`, 바꾸면 `TreeCase`).
3. 기대값을 **실제 사이트에서 먼저 재서**(탐색 스크립트는 임시 폴더에) 케이스 표에 적는다. 코드를 읽고 짐작한 값은 쓰지 않는다.
4. 함수 위에 `# 기능: … · F-… · T-…` 주석과 `@feature("F-…")`를 붙인다.
5. `docs/test-map.md`에 한 줄을 더한다.
6. `manage.py test tests.test_<도메인>` → `tools/check_ids.py` → `tools/check_test_standard.py` 순서로 돌린다.
