"""DB 건수 · 내용 스냅샷 (올리기 전후 데이터 보존 확인용, docs/ROADMAP.md 단계 3).

표준 라이브러리만 쓴다(어떤 가상환경의 Python으로도 돈다). DB는 **읽기 전용**으로만 연다.

사용
  python tools/db_snapshot.py save  <DB파일> <출력.json>    # 지금 DB의 건수 · 해시를 저장
  python tools/db_snapshot.py compare <기준.json> <DB파일>   # 기준과 지금 DB를 비교 (같으면 끝 코드 0)

저장하는 것
  - tables: 모든 테이블의 행 수
  - pages : wagtailcore_page의 (id, title, slug, live) 해시
  - bodies: 프로젝트 테이블(base_ · blog_ · breads_ · locations_)의 `body` 열을 JSON으로 읽어 정규화한 값의 행별 해시
            (StreamField가 TextField → JSONField로 바뀌어도 내용이 같으면 해시가 같다)
비교 규칙
  - 기준에 있던 테이블은 행 수가 같아야 한다. 올린 판이 새로 만든 테이블은 「참고」로만 알린다
  - 기준에 있던 테이블이 사라지면 「사라짐」으로 알린다(올린 판이 일부러 없앤 것인지 사람이 판단)
  - 올린 판이 **일부러** 바꾸는 것은 아래 상수로 정한다(근거는 docs/upgrade-log.md)
    · FRAMEWORK_TABLES: 새 앱 · 모델이 행을 더 만든다(권한 · 콘텐츠 타입 · 마이그레이션 이력). 이미지 축소본 캐시도 렌더 때 늘어난다. 행 수가 줄지만 않으면 「참고」
    · RENAMED_TABLES: Wagtail이 모델을 다른 앱으로 옮겼다(검색어). 새 이름의 행 수가 기준과 같아야 한다
  - pages · bodies 해시가 다르면 불일치다
끝 코드: 0 같음, 1 불일치, 2 사용 오류
"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

PROJECT_PREFIXES = ("base_", "blog_", "breads_", "locations_")
# wagtailimages_rendition은 화면을 렌더할 때 이미지 축소본을 필요할 때 만들어 두는 캐시라 늘어날 수 있다
FRAMEWORK_TABLES = {"auth_permission", "django_content_type", "django_migrations", "wagtailimages_rendition"}
RENAMED_TABLES = {
    "wagtailsearch_query": "wagtailsearchpromotions_query",
    "wagtailsearch_querydailyhits": "wagtailsearchpromotions_querydailyhits",
}


def connect(path):
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"[오류] DB 파일이 없다: {p}")
    return sqlite3.connect(f"file:{p.resolve().as_posix()}?mode=ro", uri=True)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def canonical_body(raw):
    """TextField(JSON 글자) 이든 JSONField 이든 같은 값이 되게 정규화한다."""
    if raw is None:
        return None
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return raw


def snapshot(db):
    con = connect(db)
    tables = [r[0] for r in con.execute(
        "select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name")]
    out = {"tables": {}, "pages": None, "bodies": {}}
    for t in tables:
        out["tables"][t] = con.execute(f'select count(*) from "{t}"').fetchone()[0]
    if "wagtailcore_page" in tables:
        rows = con.execute("select id, title, slug, live from wagtailcore_page order by id").fetchall()
        out["pages"] = digest([list(r) for r in rows])
    for t in tables:
        if not t.startswith(PROJECT_PREFIXES):
            continue
        cols = [r[1] for r in con.execute(f'pragma table_info("{t}")')]
        if "body" not in cols:
            continue
        pk = "page_ptr_id" if "page_ptr_id" in cols else ("id" if "id" in cols else None)
        if pk is None:
            continue
        rows = con.execute(f'select "{pk}", body from "{t}" order by "{pk}"').fetchall()
        out["bodies"][t] = {str(i): digest(canonical_body(b)) for i, b in rows}
    con.close()
    return out


def cmd_save(db, dest):
    snap = snapshot(db)
    Path(dest).write_text(json.dumps(snap, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    n_rows = sum(snap["tables"].values())
    n_body = sum(len(v) for v in snap["bodies"].values())
    print(f"[저장] {dest} — 테이블 {len(snap['tables'])}개 · 행 합계 {n_rows} · 본문 해시 {n_body}개 · "
          f"페이지 {snap['tables'].get('wagtailcore_page', '?')} · 이미지 {snap['tables'].get('wagtailimages_image', '?')}")
    return 0


def cmd_compare(base_json, db):
    base = json.loads(Path(base_json).read_text(encoding="utf-8"))
    now = snapshot(db)
    bad, info = [], []
    for t, n in base["tables"].items():
        if t in RENAMED_TABLES:
            new = RENAMED_TABLES[t]
            got = now["tables"].get(new)
            if got != n:
                bad.append(f"[불일치·건수] {t} → {new}: 기준 {n} → 지금 {got}")
            else:
                info.append(f"[허용·이름 이동] {t} → {new}: {n}행 그대로")
        elif t not in now["tables"]:
            if n:
                bad.append(f"[불일치·사라짐] 테이블 {t}에 기준 {n}행이 있었는데 사라졌다")
            else:
                info.append(f"[사라짐] 테이블 {t} (기준 0행) — 올린 판이 없앤 것인지 확인")
        elif t in FRAMEWORK_TABLES and now["tables"][t] >= n:
            info.append(f"[허용·프레임워크] {t}: 기준 {n} → 지금 {now['tables'][t]}")
        elif now["tables"][t] != n:
            bad.append(f"[불일치·건수] {t}: 기준 {n} → 지금 {now['tables'][t]}")
    for t in sorted(set(now["tables"]) - set(base["tables"]) - set(RENAMED_TABLES.values())):
        info.append(f"[참고] 새 테이블 {t} ({now['tables'][t]}행)")
    if base["pages"] != now["pages"]:
        bad.append("[불일치·페이지] wagtailcore_page의 (id · 제목 · 슬러그 · 공개 여부) 해시가 다르다")
    for t, rows in base["bodies"].items():
        cur = now["bodies"].get(t)
        if cur is None:
            bad.append(f"[불일치·본문] {t}.body를 읽을 수 없다")
            continue
        for pk, h in rows.items():
            if cur.get(pk) != h:
                bad.append(f"[불일치·본문] {t} id={pk}의 body 내용이 다르다")
        for pk in sorted(set(cur) - set(rows)):
            bad.append(f"[불일치·본문] {t} id={pk}가 새로 생겼다")
    for line in bad + info:
        print(line)
    checked = len(base["tables"])
    print(f"[요약] 기준 테이블 {checked}개 비교 · 불일치 {len(bad)} · 참고 {len(info)}")
    return 1 if bad else 0


def main(argv):
    if len(argv) == 4 and argv[1] == "save":
        return cmd_save(argv[2], argv[3])
    if len(argv) == 4 and argv[1] == "compare":
        return cmd_compare(argv[2], argv[3])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
