"""기능 ID · 테스트 ID 검사기 (CLAUDE.md 4-3).

검사 항목: 형식 위반 · 중복 · 누락 · 끊어진 참조 · 삭제된 ID 재사용.
읽는 곳: docs/glossary.md · docs/features.md · docs/test-map.md · tests/**/*.py
고치지 않는다(읽기 전용). 오류가 있으면 종료 코드 1.

사용: python tools/check_ids.py [--strict]
  --strict : 테스트가 없는 기능(누락 경고)도 오류로 센다. 전체 회귀 전에 쓴다.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
TESTS = ROOT / "tests"

F_RE = re.compile(r"^F-([A-Z]+)-(\d{3})$")
T_RE = re.compile(r"^T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})$")
# 형식이 틀린 ID도 잡으려는 느슨한 후보 (플레이스홀더 `F-{DOMAIN}`은 걸리지 않는다)
CAND_RE = re.compile(r"\b[FT]-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+\b")
CODE_CELL_RE = re.compile(r"^`([A-Z0-9_]+)`$")

_warned_domains = set()
errors = []    # (분류, 메시지)
warnings = []  # (분류, 메시지)


def err(kind, msg):
    errors.append((kind, msg))


def warn(kind, msg):
    warnings.append((kind, msg))


def read(path):
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return None


def table_rows(lines, section_keyword):
    """'## ...키워드...' 절 안의 표 데이터 행을 (줄번호, 칸 리스트)로 돌려준다."""
    inside = False
    for no, line in enumerate(lines, 1):
        if line.startswith("## "):
            inside = section_keyword in line
            continue
        if not inside or not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue  # 구분선
        yield no, cells


def load_glossary():
    lines = read(DOCS / "glossary.md")
    if lines is None:
        err("누락", "docs/glossary.md가 없다")
        return {}, {}
    out = {}
    for sec in ("DOMAIN", "TYPE"):
        terms = {}
        for no, cells in table_rows(lines, sec):
            m = CODE_CELL_RE.match(cells[0]) if cells else None
            if m:
                status = cells[2] if len(cells) > 2 else ""
                terms[m.group(1)] = (status, no)
        out[sec] = terms
    return out["DOMAIN"], out["TYPE"]


def check_format(id_, where, domains, types):
    """ID 형식과 DOMAIN · TYPE 용어를 검사한다. 형식이 맞으면 True."""
    fm, tm = F_RE.match(id_), T_RE.match(id_)
    if not (fm or tm):
        err("형식 위반", f"{id_} ({where}) - F-{{DOMAIN}}-{{NNN}} 또는 T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}}이 아니다")
        return False
    domain = (fm or tm).group(1)
    if domain not in domains:
        err("형식 위반", f"{id_} ({where}) - DOMAIN {domain}이 docs/glossary.md에 없다")
    elif domains[domain][0] != "승인" and domain not in _warned_domains:
        _warned_domains.add(domain)
        warn("승인 대기", f"DOMAIN {domain}이 아직 '승인'이 아니다 (처음 쓰인 곳: {id_} {where})")
    if tm:
        tp = tm.group(3)
        if tp not in types:
            err("형식 위반", f"{id_} ({where}) - TYPE {tp}가 docs/glossary.md에 없다")
    return True


deferred = set()


def load_features():
    lines = read(DOCS / "features.md")
    if lines is None:
        err("누락", "docs/features.md가 없다")
        return {}, {}
    active, deleted = {}, {}
    for no, cells in table_rows(lines, "기능 목록"):
        if cells and CAND_RE.fullmatch(cells[0]):
            if cells[0] in active:
                err("중복", f"{cells[0]} - docs/features.md:{active[cells[0]]}과 :{no}에 두 번 나온다")
            active.setdefault(cells[0], no)
            if cells[-1].strip() == "보류":      # 브라우저 등 지금 도구로 못 재는 기능: 테스트 없음 경고에서 뺀다
                deferred.add(cells[0])
    for no, cells in table_rows(lines, "삭제된 ID"):
        if cells and CAND_RE.fullmatch(cells[0]):
            if cells[0] in deleted:
                err("중복", f"{cells[0]} - 삭제된 ID 표에 두 번 나온다 (docs/features.md:{no})")
            deleted.setdefault(cells[0], no)
    return active, deleted


def load_map():
    """매핑표 -> {테스트ID: (줄번호, [기능ID...])}"""
    lines = read(DOCS / "test-map.md")
    if lines is None:
        err("누락", "docs/test-map.md가 없다")
        return {}
    out = {}
    for no, cells in table_rows(lines, "매핑"):
        if not cells or not CAND_RE.fullmatch(cells[0]):
            continue
        feats = [f.strip() for f in (cells[1] if len(cells) > 1 else "").split(",") if f.strip()]
        if cells[0] in out:
            err("중복", f"{cells[0]} - docs/test-map.md:{out[cells[0]][0]}과 :{no}에 두 번 나온다")
            continue
        out[cells[0]] = (no, feats)
    return out


def load_tests():
    """tests/**/*.py -> [(파일, 줄, 함수이름, [T-ID], [F-ID])]  주석 · 마커는 def 바로 위에서 모은다."""
    found = []
    if not TESTS.is_dir():
        return found
    for path in sorted(TESTS.rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        pend_t, pend_f = [], []
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            m = re.match(r"(?:async\s+)?def\s+(test\w*)\s*\(", stripped)
            if m:
                found.append((rel, no, m.group(1), pend_t, pend_f))
                pend_t, pend_f = [], []
                continue
            if stripped.startswith("#") or stripped.startswith("@"):
                for cand in CAND_RE.findall(stripped):
                    (pend_t if cand.startswith("T-") else pend_f).append(cand)
            elif stripped and not stripped.startswith(("class ", '"""', "'''")):
                pend_t, pend_f = [], []
    return found


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    strict = "--strict" in sys.argv[1:]
    domains, types = load_glossary()
    active, deleted = load_features()
    tmap = load_map()
    tests = load_tests()

    # 형식
    for fid, no in active.items():
        check_format(fid, f"docs/features.md:{no}", domains, types)
    for fid, no in deleted.items():
        check_format(fid, f"docs/features.md:{no} 삭제된 ID", domains, types)
    for tid, (no, feats) in tmap.items():
        check_format(tid, f"docs/test-map.md:{no}", domains, types)
        for f in feats:
            check_format(f, f"docs/test-map.md:{no}", domains, types)

    # 삭제된 ID 재사용
    for fid in sorted(set(active) & set(deleted)):
        err("끊어진 참조", f"{fid} - 삭제된 ID인데 기능 목록에 다시 있다(재사용 금지)")

    # 테스트 코드의 ID
    test_ids = defaultdict(list)  # T-ID -> [(파일:줄, 함수)]
    for rel, no, name, tids, fids in tests:
        where = f"{rel}:{no}"
        if not tids:
            err("누락", f"{where} {name} - 테스트 ID(T-…) 주석이 없다")
        if not fids:
            err("누락", f"{where} {name} - 검증 대상 기능 ID(F-…) 마커 · 주석이 없다")
        for t in tids:
            if check_format(t, where, domains, types):
                test_ids[t].append((where, name))
        for f in fids:
            if check_format(f, where, domains, types):
                if f not in active:
                    err("끊어진 참조", f"{f} ({where} {name}) - docs/features.md 기능 목록에 없다")
        # 테스트 ID의 앞 {DOMAIN}-{NNN}은 그 기능과 맞아야 한다
        for t in tids:
            m = T_RE.match(t)
            if m and f"F-{m.group(1)}-{m.group(2)}" not in active:
                err("끊어진 참조", f"{t} ({where}) - 대응하는 기능 F-{m.group(1)}-{m.group(2)}가 없다")
    for t, spots in test_ids.items():
        if len({name for _, name in spots}) > 1 or len(spots) > 1:
            err("중복", f"{t} - " + ", ".join(w for w, _ in spots) + "에 둘 이상 붙었다")

    # 매핑 ↔ 코드 ↔ 기능
    for tid, (no, feats) in tmap.items():
        if not feats:
            err("누락", f"{tid} (docs/test-map.md:{no}) - 검증하는 기능 ID가 비어 있다")
        for f in feats:
            if f not in active:
                err("끊어진 참조", f"{f} (docs/test-map.md:{no}) - docs/features.md 기능 목록에 없다")
        if tid not in test_ids:
            err("끊어진 참조", f"{tid} (docs/test-map.md:{no}) - tests/ 코드에 이 테스트 ID가 없다")
    mapped = {f for _, feats in tmap.values() for f in feats}
    for tid, spots in test_ids.items():
        if tid not in tmap:
            err("누락", f"{tid} ({spots[0][0]}) - docs/test-map.md 매핑에 없다")
    # 코드의 F-마커와 매핑표가 같은 기능을 가리키는가
    for rel, no, name, tids, fids in tests:
        for t in tids:
            if t in tmap:
                extra = set(fids) - set(tmap[t][1])
                if extra:
                    err("끊어진 참조", f"{t} ({rel}:{no}) - 코드 마커 {sorted(extra)}가 매핑표에 없다")
    # 테스트 없는 기능
    for fid, no in active.items():
        if fid not in mapped and fid not in deferred:
            (err if strict else warn)("누락", f"{fid} (docs/features.md:{no}) - 이 기능을 검증하는 테스트가 없다")

    # 출력
    print(f"기능 {len(active)}개 · 삭제된 ID {len(deleted)}개 · 매핑 {len(tmap)}줄 · 테스트 함수 {len(tests)}개")
    for label, items in (("오류", errors), ("경고", warnings)):
        for kind in ("형식 위반", "중복", "누락", "끊어진 참조", "승인 대기"):
            for k, msg in items:
                if k == kind:
                    print(f"[{label}·{kind}] {msg}")
    summary = {k: sum(1 for kk, _ in errors if kk == k) for k in ("형식 위반", "중복", "누락", "끊어진 참조")}
    print("[요약] " + " · ".join(f"{k} {v}" for k, v in summary.items())
          + f" · 경고 {len(warnings)}" + (" (--strict)" if strict else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
