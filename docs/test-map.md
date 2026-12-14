# 기능 ↔ 테스트 매핑

- 목적: 테스트 ID가 검증하는 기능 ID를 다대다로 기록한다 (CLAUDE.md 4-3)
- 작성일: 2026-12-14
- 상태: 초안 — 도메인별 테스트 파일(`tests/test_*.py`)의 마커와 일치. 테스트를 바꾸면 같이 고친다

규칙
- 한 줄 = 테스트 하나. 검증하는 기능이 여럿이면 둘째 칸에 `,`로 이어 모두 적는다.
- 테스트 ID는 `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`이다. 앞의 `{DOMAIN}-{NNN}`은 그 테스트의 주된 기능이다.
- 테스트 코드에는 같은 ID를 바로 위 주석에 적고 `@feature("F-…")`를 붙인다.
- 테스트나 기능을 추가 · 변경 · 삭제하면 이 표를 같이 고친다.
- `tools/check_ids.py`가 이 표의 첫 두 칸을 읽는다.

## 매핑

| 테스트 ID | 검증하는 기능 ID | 비고 |
|---|---|---|
| T-API-001-FUNC-001 | F-API-001 | 페이지 목록 API (`test_api.py`) |
| T-API-001-INT-001 | F-API-001, F-API-002, F-API-006 | 정합성 (`test_api.py`) |
| T-API-002-FUNC-001 | F-API-002 | 페이지 상세 API (`test_api.py`) |
| T-API-003-FUNC-001 | F-API-003 | 페이지 API 조회 조건 (`test_api.py`) |
| T-API-003-INT-001 | F-API-001, F-API-003 | 정합성 (`test_api.py`) |
| T-API-004-FUNC-001 | F-API-004 | 이미지 API (`test_api.py`) |
| T-API-005-FUNC-001 | F-API-005 | 문서 API (`test_api.py`) |
| T-API-006-FUNC-001 | F-API-006 | 사이트맵 (`test_api.py`) |
| T-API-007-FUNC-001 | F-API-007 | 잘못된 요청 (`test_api.py`) |
| T-BLOG-001-FUNC-001 | F-BLOG-001 | 블로그 목록 (`test_blog.py`) |
| T-BLOG-001-FUNC-002 | F-BLOG-001 | 블로그 목록 (`test_blog.py`) |
| T-BLOG-001-FUNC-003 | F-BLOG-001 | 블로그 목록 (게시 취소) (`test_blog.py`) |
| T-BLOG-002-FUNC-001 | F-BLOG-002 | 글 없음 안내 (`test_blog.py`) |
| T-BLOG-003-FUNC-001 | F-BLOG-003 | 태그 목록 (`test_blog.py`) |
| T-BLOG-003-FUNC-002 | F-BLOG-003 | 태그 목록 (`test_blog.py`) |
| T-BLOG-004-FUNC-001 | F-BLOG-004 | 태그별 글 (`test_blog.py`) |
| T-BLOG-004-FUNC-002 | F-BLOG-004 | 태그 슬러그 형식 오류 (`test_blog.py`) |
| T-BLOG-004-FUNC-003 | F-BLOG-004 | 태그별 글 (게시 취소) (`test_blog.py`) |
| T-BLOG-004-INT-001 | F-BLOG-004 | 태그 화면의 페이지 맥락 없음 (`test_blog.py`) |
| T-BLOG-005-FUNC-001 | F-BLOG-005 | 태그 이동 (`test_blog.py`) |
| T-BLOG-005-FUNC-002 | F-BLOG-005 | 태그 이동 (태그는 있고 공개 글이 없음) (`test_blog.py`) |
| T-BLOG-006-FUNC-001 | F-BLOG-006 | 블로그 글 상세 (`test_blog.py`) |
| T-BLOG-006-FUNC-002 | F-BLOG-006 | 블로그 글 상세 (`test_blog.py`) |
| T-BREADS-001-FUNC-001 | F-BREADS-001 | 빵 목록 (`test_breads.py`) |
| T-BREADS-001-FUNC-002 | F-BREADS-001 | 빵 목록 (`test_breads.py`) |
| T-BREADS-002-FUNC-001 | F-BREADS-002 | 빵 목록 쪽 나누기 (한 쪽) (`test_breads.py`) |
| T-BREADS-002-FUNC-002 | F-BREADS-002 | 빵 목록 쪽 나누기 (`test_breads.py`) |
| T-BREADS-003-FUNC-001 | F-BREADS-003 | 빵 목록 쪽 이동 링크 (`test_breads.py`) |
| T-BREADS-003-FUNC-002 | F-BREADS-003 | 빵 목록 쪽 이동 링크 (`test_breads.py`) |
| T-BREADS-004-FUNC-001 | F-BREADS-004 | 빵 상세 (`test_breads.py`) |
| T-BREADS-004-FUNC-002 | F-BREADS-004 | 빵 상세 (`test_breads.py`) |
| T-BREADS-005-FUNC-001 | F-BREADS-005 | 빵 속성 (`test_breads.py`) |
| T-BREADS-005-FUNC-002 | F-BREADS-005 | 빵 속성 (`test_breads.py`) |
| T-DATA-001-FUNC-001 | F-DATA-001 | 초기 데이터 페이지 수 (`test_data.py`) |
| T-DATA-001-FUNC-002 | F-DATA-001 | 초기 데이터 적재의 반복 (`test_data.py`) |
| T-DATA-002-FUNC-001 | F-DATA-002 | 초기 데이터 이미지 (`test_data.py`) |
| T-DATA-003-FUNC-001 | F-DATA-003 | 기본 사이트 교체 (`test_data.py`) |
| T-DATA-004-FUNC-001 | F-DATA-004 | 연관 데이터 (`test_data.py`) |
| T-FORM-001-FUNC-001 | F-FORM-001 | 문의 폼 표시 (`test_form.py`) |
| T-FORM-001-FUNC-002 | F-FORM-001 | 문의 폼 표시 (항목 변형) (`test_form.py`) |
| T-FORM-002-FUNC-001 | F-FORM-002 | 입력 오류 처리 (`test_form.py`) |
| T-FORM-002-FUNC-002 | F-FORM-002 | 입력 오류 처리 (한도 경계) (`test_form.py`) |
| T-FORM-003-FUNC-001 | F-FORM-003 | 제출 성공 (`test_form.py`) |
| T-FORM-003-FUNC-002 | F-FORM-003 | 제출 성공 (`test_form.py`) |
| T-FORM-003-INT-001 | F-FORM-002, F-FORM-003 | 제출 정합성 (`test_form.py`) |
| T-GALLERY-001-FUNC-001 | F-GALLERY-001 | 갤러리 이미지 목록 (`test_gallery.py`) |
| T-GALLERY-001-FUNC-002 | F-GALLERY-001 | 갤러리 이미지 목록 (`test_gallery.py`) |
| T-GALLERY-001-INT-001 | F-GALLERY-001 | 갤러리 정합성 (`test_gallery.py`) |
| T-GALLERY-002-FUNC-001 | F-GALLERY-002 | 갤러리 히어로 (`test_gallery.py`) |
| T-GALLERY-002-FUNC-002 | F-GALLERY-002 | 갤러리 히어로 (`test_gallery.py`) |
| T-HOME-001-FUNC-001 | F-HOME-001 | 홈 히어로 (`test_home.py`) |
| T-HOME-001-FUNC-002 | F-HOME-001 | 홈 히어로 (`test_home.py`) |
| T-HOME-002-FUNC-001 | F-HOME-002 | 홈 프로모 (`test_home.py`) |
| T-HOME-002-FUNC-002 | F-HOME-002 | 홈 프로모 (`test_home.py`) |
| T-HOME-003-FUNC-001 | F-HOME-003, F-HOME-004, F-HOME-005 | 추천 섹션 1·2·3 (`test_home.py`) |
| T-HOME-003-FUNC-002 | F-HOME-003 | 추천 섹션 1 (최대 4) (`test_home.py`) |
| T-HOME-003-FUNC-003 | F-HOME-003 | 추천 섹션 1 (연결 안 됨) (`test_home.py`) |
| T-HOME-004-FUNC-001 | F-HOME-004 | 추천 섹션 2 (최대 3, 소개문 15단어) (`test_home.py`) |
| T-HOME-005-FUNC-001 | F-HOME-005 | 추천 섹션 3 (최대 6) (`test_home.py`) |
| T-HOME-006-FUNC-001 | F-HOME-006 | 본문 블록 렌더 (인용 (`test_home.py`) |
| T-HOME-006-FUNC-002 | F-HOME-006 | 본문 블록 렌더 (`test_home.py`) |
| T-HOME-007-FUNC-001 | F-HOME-007 | 상단 메뉴 (`test_home.py`) |
| T-HOME-007-FUNC-002 | F-HOME-007 | 상단 메뉴 (`test_home.py`) |
| T-HOME-007-FUNC-003 | F-HOME-007 | 하위 메뉴(드롭다운) (`test_home.py`) |
| T-HOME-008-FUNC-001 | F-HOME-008 | 빵 부스러기 (`test_home.py`) |
| T-HOME-008-FUNC-002 | F-HOME-008 | 빵 부스러기 (`test_home.py`) |
| T-HOME-009-FUNC-001 | F-HOME-009 | 푸터 문구 (`test_home.py`) |
| T-HOME-009-FUNC-002 | F-HOME-009 | 푸터 문구 (`test_home.py`) |
| T-HOME-010-FUNC-001 | F-HOME-010 | 일반 페이지 (`test_home.py`) |
| T-HOME-010-FUNC-002 | F-HOME-010 | 일반 페이지 (`test_home.py`) |
| T-HOME-011-FUNC-001 | F-HOME-011 | 404 화면 (`test_home.py`) |
| T-HOME-011-FUNC-002 | F-HOME-011 | 404 화면 모양 (`test_home.py`) |
| T-HOME-012-FUNC-001 | F-HOME-012 | 화면 제목 (`test_home.py`) |
| T-HOME-012-FUNC-002 | F-HOME-012 | 화면 제목 (`test_home.py`) |
| T-HOME-013-FUNC-001 | F-HOME-013 | 공개 상태 반영 (`test_home.py`) |
| T-HOME-014-FUNC-001 | F-HOME-014 | 비밀번호 보호 페이지 (`test_home.py`) |
| T-HOME-015-FUNC-001 | F-HOME-015 | 슬래시 없는 주소 이동 (`test_home.py`) |
| T-LOCATIONS-001-FUNC-001 | F-LOCATIONS-001 | 지점 목록 (`test_locations.py`) |
| T-LOCATIONS-001-FUNC-002 | F-LOCATIONS-001 | 지점 목록 (게시 취소 (`test_locations.py`) |
| T-LOCATIONS-002-FUNC-001 | F-LOCATIONS-002 | 영업 중 (`test_locations.py`) |
| T-LOCATIONS-002-FUNC-002 | F-LOCATIONS-002 | 영업 중 (`test_locations.py`) |
| T-LOCATIONS-003-FUNC-001 | F-LOCATIONS-003 | 영업시간 표 (`test_locations.py`) |
| T-LOCATIONS-003-FUNC-002 | F-LOCATIONS-003 | 영업시간 표 (줄 없음) (`test_locations.py`) |
| T-LOCATIONS-004-FUNC-001 | F-LOCATIONS-004 | 주소 (`test_locations.py`) |
| T-LOCATIONS-004-FUNC-002 | F-LOCATIONS-004 | 주소 (`test_locations.py`) |
| T-LOCATIONS-004-FUNC-003 | F-LOCATIONS-004 | 주소 (`test_locations.py`) |
| T-SEARCH-001-FUNC-001 | F-SEARCH-001 | 검색어 없음 (`test_search.py`) |
| T-SEARCH-002-FUNC-001 | F-SEARCH-002, F-SEARCH-003 | 검색 결과 (`test_search.py`) |
| T-SEARCH-002-FUNC-002 | F-SEARCH-002 | 검색 결과 (게시 취소) (`test_search.py`) |
| T-SEARCH-004-FUNC-001 | F-SEARCH-004 | 검색 결과 쪽 나누기 (`test_search.py`) |
| T-SEARCH-005-FUNC-001 | F-SEARCH-005 | 검색어 기록 (`test_search.py`) |
| T-SEARCH-006-FUNC-001 | F-SEARCH-006 | 공백 검색어 오류 (`test_search.py`) |
