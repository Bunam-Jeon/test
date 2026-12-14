"""변경 영향 선별: git diff -> 영향받는 기능 -> 관련 테스트만 고른다 (docs/CODE_MAP.md).

사용
  python tools/impact.py                      # 기준 HEAD와 지금 작업 폴더의 차이로 선별 (계획만 보여 준다)
  python tools/impact.py --base legacy-start  # 비교 기준을 바꾼다 (태그 · 커밋)
  python tools/impact.py --run                # 선별한 테스트와 필요한 검사를 실제로 돌린다
  python tools/impact.py --files a.py b.html  # git 대신 파일 목록을 직접 준다
  python tools/impact.py --final --run        # 최종 병합 전: 전체 회귀 + 모든 검사
  python tools/impact.py --feature F-BLOG-001 # 기능 하나의 코드 · 테스트 조회
  python tools/impact.py --source bakerydemo/search/views.py   # 파일 하나가 영향 주는 기능 · 테스트 조회
  python tools/impact.py --matrix             # 기능별 코드 · 테스트 표

규칙(CLAUDE.md 2-3 · 4-4): 영향 범위를 확정할 수 없는 변경은 전체 테스트를 돌린다.
  - 전체로 가는 경우: 전역 파일(설정 · 라우팅 · 의존성 · 마이그레이션 · 초기 데이터 · 테스트 공통 부품),
    어느 단위에도 속하지 않는 파일(미분류), 테스트가 없는 기능(미측정)만 영향받는 변경, 지운 테스트 파일.
끝 코드: 0 정상(계획 출력 또는 실행 통과), 1 테스트 · 검사 실패, 2 사용 오류.
"""
import argparse
import subprocess
import sys

import mapping as mp

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

CHECKS = {
    "ids": ["tools/check_ids.py", "--strict"],
    "standard": ["tools/check_test_standard.py"],
    "map": ["tools/check_map.py"],
}


def analyze(changed):
    cm = mp.load_code_map()
    features = mp.load_features()
    ftests = mp.feature_tests(mp.load_test_map())
    tests = mp.scan_tests()
    by_file = {}
    for t in tests:
        by_file.setdefault(t["file"], []).append(t)

    plan = {"files": [], "full": [], "features": {}, "tests": set(), "checks": set(), "unmeasured": [], "notes": []}
    for path in changed:
        c = mp.classify(path, cm)
        kind = c["kind"]
        plan["files"].append((path, kind))
        if kind == "ignore":
            continue
        if kind == "check_only":
            plan["checks"].update(c["run"])
        elif kind == "global":
            plan["full"].append(f"{path} — {c['reason']}")
        elif kind == "unclassified":
            plan["full"].append(f"{path} — 어느 매핑에도 없다(미분류). docs/code-map.json에 더해야 한다")
            plan["notes"].append(f"[누락] 미분류 파일: {path}")
        elif kind == "test_file":
            if (mp.ROOT / path).exists():
                plan["tests"].update(t["label"] for t in by_file.get(path, []))
            else:
                plan["full"].append(f"{path} — 테스트 파일이 지워졌다")
        elif kind == "unit":
            for u in c["units"]:
                fs = mp.expand(u["features"], features)
                if not fs:
                    plan["full"].append(f"{path} — {u['id']}는 자동 테스트가 못 재는 코드다(미측정)")
                    plan["unmeasured"].append(path)
                for f in fs:
                    plan["features"].setdefault(f, set()).add(u["id"])
    # 기능 -> 테스트
    label_of = {t["id"]: t["label"] for t in tests}
    for f in sorted(plan["features"]):
        ids = ftests.get(f, [])
        labels = [label_of[i] for i in ids if i in label_of]
        if not labels:
            plan["full"].append(f"{f} — 이 기능을 검증하는 테스트가 없다(미측정: 상태 {features.get(f, '?')})")
            plan["unmeasured"].append(f)
        plan["tests"].update(labels)
    return plan


def show(plan, base, total_tests):
    print(f"[변경 파일 {len(plan['files'])}개] 기준 {base}")
    for p, k in plan["files"]:
        print(f"  {k:12} {p}")
    if plan["features"]:
        print(f"[영향받는 기능 {len(plan['features'])}개]")
        for f in sorted(plan["features"]):
            print(f"  {f}  ← {', '.join(sorted(plan['features'][f]))}")
    full = bool(plan["full"])
    if full:
        print("[전체 테스트로 간다] 이유:")
        seen = set()
        for r in plan["full"]:
            if r not in seen:
                seen.add(r)
                print(f"  - {r}")
    elif plan["tests"]:
        print(f"[선별한 테스트] {len(plan['tests'])}개 / 전체 {total_tests}개")
    else:
        print("[선별한 테스트] 없음 — 테스트에 영향 주는 변경이 아니다")
    if plan["checks"]:
        print(f"[돌릴 검사] {', '.join(sorted(plan['checks']))}")
    for n in plan["notes"]:
        print(n)
    return full


def run_plan(plan, full, final):
    code = 0
    py = sys.executable
    cmd = [py, "-X", "utf8", "-W", "ignore", "manage.py", "test"]
    if full or final:
        cmd.append("tests")
    elif plan["tests"]:
        cmd += sorted(plan["tests"])
    else:
        cmd = None
    checks = set(plan["checks"])
    if final or full:
        checks |= set(CHECKS)
    if cmd:
        print("\n$ " + " ".join(cmd[1:]))
        code |= subprocess.run(cmd, cwd=mp.ROOT).returncode != 0
    for name in sorted(checks):
        c = [py, "-X", "utf8", *CHECKS[name]]
        print("\n$ " + " ".join(c[1:]))
        code |= subprocess.run(c, cwd=mp.ROOT).returncode != 0
    print("\n[결과] " + ("실패가 있다" if code else "통과"))
    return int(bool(code))


def query_feature(fid):
    cm, features = mp.load_code_map(), mp.load_features()
    if fid not in features:
        print(f"[오류] {fid}는 docs/features.md에 없다")
        return 2
    ftests = mp.feature_tests(mp.load_test_map())
    print(f"{fid} (상태 {features[fid]})")
    print("코드:")
    for u in cm["units"]:
        if fid in mp.expand(u["features"], features):
            print(f"  {u['id']} [{u['kind']}] {u['name']}" + (f" — {u['via']}" if u["via"] else ""))
            for g in u["files"]:
                print(f"      {g}")
    print("전역(바뀌면 전체 테스트):")
    for g in cm["global"]:
        print(f"  {', '.join(g['files'])}")
    print("테스트:")
    for t in sorted(ftests.get(fid, [])) or ["(없음)"]:
        print(f"  {t}")
    return 0


def query_source(path):
    cm = mp.load_code_map()
    plan = analyze([path])
    c = mp.classify(path, cm)
    print(f"{path} → {c['kind']}" + (f" ({c['reason']})" if c.get("reason") else ""))
    show(plan, "-", len(mp.scan_tests()))
    return 0


def matrix():
    cm, features = mp.load_code_map(), mp.load_features()
    ftests = mp.feature_tests(mp.load_test_map())
    print("| 기능 | 상태 | 코드 단위 | 테스트 수 |\n|---|---|---|---|")
    for f, st in features.items():
        units = [u["id"] for u in cm["units"] if f in mp.expand(u["features"], features)]
        print(f"| {f} | {st} | {', '.join(units) or '(없음)'} | {len(ftests.get(f, []))} |")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--final", action="store_true", help="최종 병합 전 전체 회귀 + 모든 검사")
    ap.add_argument("--feature")
    ap.add_argument("--source")
    ap.add_argument("--matrix", action="store_true")
    a = ap.parse_args()
    if a.feature:
        return query_feature(a.feature)
    if a.source:
        return query_source(a.source.replace("\\", "/"))
    if a.matrix:
        return matrix()
    try:
        changed = [f.replace("\\", "/") for f in a.files] if a.files is not None else mp.changed_files(a.base)
    except RuntimeError as e:
        print(f"[오류] {e}")
        return 2
    plan = analyze(changed)
    full = show(plan, a.base if a.files is None else "(직접 지정)", len(mp.scan_tests()))
    if a.final:
        print("[최종 병합 전] 전체 회귀 + 모든 검사를 돌린다")
    if a.run:
        return run_plan(plan, full, a.final)
    print("\n(계획만 출력했다. 실제로 돌리려면 --run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
