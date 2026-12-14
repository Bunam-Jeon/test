# 기준점 기록

- 목적: 올리기 전 기준점과 특성화 기대값을 어떻게 얻었는지 남긴다
- 작성일: 2026-12-14
- 상태: 준비 완료, **커밋 `B0` 대기** — 테스트 통과 · DB 복사 · 스냅샷은 끝났고, 기준 커밋은 사용자가 만든다(아래 「기준 태그」)

## 기준 태그
- 원본 태그: `legacy-start` (2022-04-11 원본 그대로)
- 테스트를 커밋한 기준 커밋(`B0`): **(미정 — 사용자가 커밋한 뒤 해시를 여기에 적는다)**. 직전 커밋은 `e6ce35a`(`legacy-start`와 같은 원본)이고, `.claude/` · `CLAUDE.md` · `docs/` · `tests/` · `tools/`는 아직 추적되지 않는다
- 제안 명령(사용자가 실행): `git add -A` → `git commit -m "테스트 하네스와 올리기 기준점"` → (선택) `git tag baseline-b0`

## DB 복사본
- 원본: `bakerydemodb`
- 복사 위치: `data/bakerydemodb.baseline` (git이 무시하는 `/data` 아래라 `.gitignore`를 고치지 않았다. `git check-ignore`로 확인)
- 복사한 일시: 2026-12-14. 원본과 복사본의 크기 1,232,896바이트, SHA-256 앞 20자리 `2094e8e19ca80b66aefa`로 **동일**
- 페이지 31(루트 포함) · 이미지 37 · 컬렉션 4 · 폼 제출 1 · 검색어 3(`wagtailcore_page` · `wagtailimages_image` 등 직접 조회)
- 스냅샷: `data/baseline-snapshot.json`(`tools/db_snapshot.py save`): 테이블 77개 · 행 합계 1134 · 본문 해시 28개. 원본 DB와 비교 불일치 0. 올린 뒤 복사본에 마이그레이션하고 `db_snapshot.py compare data/baseline-snapshot.json <DB>`로 비교한다(ROADMAP 단계 3)
- 참고: 시드 데이터에서 빵 11개의 본문은 모두 비어 있다(`[]`). 본문 보존 비교는 블로그 · 지점 · 홈 · 일반 · 폼 페이지가 실제로 한다

## 설치된 판 (올리기 전)
`.venv`에는 pip가 없어 `uv pip list -p .venv\Scripts\python.exe`(읽기만)로 읽었다. Python 3.10.22.

| 패키지 | 판 |
|---|---|
| django | 4.0.10 |
| wagtail | 2.16.3 |
| wagtailfontawesome | 1.1.4 |
| django-modelcluster | 5.3 |
| django-taggit | 2.1.0 |
| django-treebeard | 4.7.1 |
| django-debug-toolbar | 3.8.1 |
| djangorestframework | 3.15.1 |
| pillow | 9.5.0 |
| willow | 1.4.1 |

나머지 28개(`anyascii` · `asgiref` · `beautifulsoup4` 4.9.3 · `django-dotenv` · `django-filter` · `draftjs-exporter` · `l18n` · `pytz` · `requests` · `setuptools` 81.0.0 · `sqlparse` · `telepath` 등)는 `..\setup\lock-2022.txt`의 38개 목록과 같다.

## 특성화 기대값 수집 방법
| 기능 ID | 수집한 방법(명령 · URL) | 수집 일시 |
|---|---|---|
| 전체 (HOME · BREADS · BLOG · LOCATIONS · GALLERY · FORM · SEARCH · API · DATA) | 테스트 DB에 `load_initial_data`를 적재한 뒤 Django 테스트 클라이언트로 각 URL을 요청해 응답 HTML · JSON · DB 행 수를 읽는다(임시 탐색 스크립트, 저장하지 않음). 읽은 값을 `tests/test_*.py`의 `Case` 표에 옮겼다. 코드를 읽고 짐작한 값은 쓰지 않았다 | 2026-12-14 |
| 영향 없음(보류) | F-FRONT-001~003: 브라우저가 필요해 아직 고정하지 못했다 | — |

수집 환경: Python 3.10.22 · Django 4.0.10 · Wagtail 2.16.3, 실행은 저장소 루트에서 `.venv\Scripts\python.exe -X utf8 -W ignore manage.py test tests`.
알려진 불안정: 블로그 글 상세의 태그 링크 순서는 실행마다 다를 수 있어 이름순으로 맞춰 비교한다. 이미지 파일 이름 해시는 비교하지 않는다(`.width-500`만).

## 테스트 결과 (기준점 시점)
2026-12-14, 저장소 루트에서 `.venv\Scripts\python.exe -X utf8 tools\impact.py --final --run`:

```
manage.py test tests        → Ran 92 tests in 19.3s · OK
check_ids.py --strict       → 형식 위반 0 · 중복 0 · 누락 0 · 끊어진 참조 0 · 경고 0
check_test_standard.py      → 파일 19개 검사 · 위반 0
check_map.py                → 파일 249개(단위 105) · 단위 17 · 기능 55 · 테스트 92 · 오류 0 · 경고 3
```
경고 3건은 F-FRONT-001~003(보류 · 미측정). 이 시점에 `tests/helpers/compat.py`의 `Query` 가져오기를 새 경로 우선으로 보강했다(ROADMAP S-a).

## 기대값 정정 (2026-12-14, 올리기 단계 4 선행, 사용자 승인)
특성화 기대값 4곳이 옛 판의 **내부 동작**을 그대로 담고 있었다. 옛 환경(Python 3.10 · Wagtail 2.16, 기준점 코드를 임시 폴더에 꺼내 DB 복사본으로 실행)으로 원인을 재현했다.
- 검색 `bread`: 옛 결과에 「Bagel」이 있었으나 Bagel의 제목 · 본문에는 bread가 없다. 옛 DB 검색이 모델 종류를 구분하지 않고 `object_id`만 모아 이미지 「Rye Bread」(id 39)와 번호가 같은 빵 Bagel(id 39)을 잘못 포함했다. 기대값에서 뺐다(`test_search` 2케이스 · `test_api`의 `search` 케이스, 6 → 5건)
- 문의 제출 저장값: `form_data`가 문자열 JSON에서 JSONField(dict)로 바뀌어 비교 방식만 바꿨다(내용 동일)
