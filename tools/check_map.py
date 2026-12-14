"""기능 - 코드 - 테스트 매핑 검사 (docs/CODE_MAP.md).

실행: .venv\\Scripts\\python.exe tools\\check_map.py [--strict]
끝 코드: 오류가 없으면 0, 있으면 1. --strict는 경고도 오류로 센다.

검사
  1. 저장소의 모든 파일이 ignore · check_only · global · test_files · 단위(unit) 중 하나에 속한다(미분류 = 오류)
  2. 매핑의 모든 글롭이 실제 파일에 하나 이상 맞는다(낡은 글롭 = 경고)
  3. 단위가 가리키는 기능이 모두 있고, 단위 ID가 고유하다
  4. 활성 기능마다 코드 단위가 하나 이상 있다(없음 = 오류)
  5. 활성 기능마다 테스트가 하나 이상 있다(보류 제외, 없음 = 오류)
  6. test-map.md의 테스트 ID가 실제 테스트 코드에 있고, 코드의 테스트 ID가 모두 test-map.md에 있다
"""
import re
import sys

import mapping as mp

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

errors, warnings = [], []


def err(kind, msg):
    errors.append(f"[오류·{kind}] {msg}")


def warn(kind, msg):
    warnings.append(f"[경고·{kind}] {msg}")


def main():
    strict = "--strict" in sys.argv
    cm = mp.load_code_map()
    features = mp.load_features()
    test_map = mp.load_test_map()
    tests = mp.scan_tests()
    files = mp.all_files()

    # 3. 단위
    ids = [u["id"] for u in cm["units"]]
    for i in {x for x in ids if ids.count(x) > 1}:
        err("중복", f"단위 ID {i}가 두 번 나온다")
    for u in cm["units"]:
        if not re.fullmatch(r"U-[A-Z0-9-]+", u["id"]):
            err("형식 위반", f"단위 ID {u['id']}는 U-대문자-숫자 형식이어야 한다")
        for p in u["features"]:
            if not mp.expand([p], features):
                err("끊어진 참조", f"{u['id']}의 기능 {p}가 docs/features.md에 없다")

    # 1. 분류
    used = set()
    for path in files:
        c = mp.classify(path, cm)
        if c["kind"] == "unclassified":
            err("누락", f"{path} — 어느 매핑에도 속하지 않는다. docs/code-map.json의 단위 · global · ignore 중 하나에 더한다")
    # 2. 낡은 글롭
    groups = ([("ignore", r) for r in cm["ignore"]] + [("check_only", r) for r in cm["check_only"]]
              + [("global", r) for r in cm["global"]] + [("unit " + u["id"], u) for u in cm["units"]])
    for name, rule in groups:
        for g in rule["files"]:
            if not any(mp.matches(f, [g]) for f in files):
                warn("낡은 글롭", f"{name}: {g} — 맞는 파일이 없다")
    for g in cm["test_files"]:
        if not any(mp.matches(f, [g]) for f in files):
            warn("낡은 글롭", f"test_files: {g} — 맞는 파일이 없다")

    # 4. 기능 -> 코드
    covered = set()
    for u in cm["units"]:
        covered |= mp.expand(u["features"], features)
    for f in features:
        if f not in covered:
            err("누락", f"{f} — 이 기능의 코드 단위가 docs/code-map.json에 없다")

    # 5. 기능 -> 테스트
    ftests = mp.feature_tests(test_map)
    for f, status in features.items():
        if f not in ftests and status != "보류":
            err("누락", f"{f} — 이 기능을 검증하는 테스트가 docs/test-map.md에 없다")
        if f not in ftests and status == "보류":
            warn("미측정", f"{f} — 보류 기능이라 테스트가 없다(바뀌면 전체 테스트로 간다)")

    # 6. 테스트 ID
    code_ids = {t["id"] for t in tests if t["id"]}
    for t in tests:
        if not t["id"]:
            err("누락", f"{t['label']} — 테스트 ID 주석이 없다")
    for tid in test_map:
        if tid not in code_ids:
            err("끊어진 참조", f"{tid} — test-map.md에는 있으나 tests/ 코드에 없다")
    for tid in code_ids:
        if tid not in test_map:
            err("누락", f"{tid} — tests/ 코드에는 있으나 test-map.md에 없다")
    for tid, fids in test_map.items():
        for f in fids:
            if f not in features:
                err("끊어진 참조", f"{tid}가 가리키는 {f}가 docs/features.md에 없다")

    for line in errors + warnings:
        print(line)
    unit_files = sum(1 for f in files if mp.classify(f, cm)["kind"] == "unit")
    print(f"[요약] 파일 {len(files)}개(단위 {unit_files}) · 단위 {len(cm['units'])}개 · 기능 {len(features)}개 · "
          f"테스트 {len(code_ids)}개 · 오류 {len(errors)} · 경고 {len(warnings)}")
    return 1 if errors or (strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
