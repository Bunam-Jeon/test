"""테스트 구축 표준 검사 (docs/TEST_STANDARD.md 6절).

실행: .venv\\Scripts\\python.exe tools\\check_test_standard.py
끝 코드: 위반이 없으면 0, 있으면 1.
"""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
FIXTURE_BASES = {"BaseCase", "TreeCase", "SeedCase", "EmptyCase"}
DIRECT_CREATE = {"create", "bulk_create", "add_child", "add_sibling", "add_root"}
BANNED_CALLS = {"sleep"}
BANNED_MODULES = {"requests", "urllib", "urllib3", "socket", "http.client"}
COMPAT = TESTS / "helpers" / "compat.py"

problems = []


def bad(kind, path, line, msg):
    problems.append(f"[{kind}] {path.relative_to(ROOT).as_posix()}:{line} - {msg}")


def base_names(cls):
    out = []
    for b in cls.bases:
        out.append(b.id if isinstance(b, ast.Name) else getattr(b, "attr", ""))
    return out


def check_file(path, tree):
    is_test_file = path.name.startswith("test_")
    for node in ast.walk(tree):
        # 가져오기
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                if path != COMPAT and (m.startswith("wagtail.core") or m == "wagtail.models"):
                    bad("가져오기", path, node.lineno, f"{m}는 tests/helpers/compat.py에서만 가져온다")
                if m.split(".")[0] in {x.split(".")[0] for x in BANNED_MODULES} and m in BANNED_MODULES:
                    bad("금지 호출", path, node.lineno, f"{m} (네트워크)는 쓰지 않는다")
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if name in BANNED_CALLS:
                bad("금지 호출", path, node.lineno, f"{name}() 는 쓰지 않는다")
            if is_test_file and isinstance(f, ast.Attribute) and name in DIRECT_CREATE:
                bad("직접 생성", path, node.lineno, f".{name}() — 데이터는 tests/factories.py의 Factory로 만든다")
    if is_test_file:
        classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
        for c in classes:
            has_test = any(isinstance(n, ast.FunctionDef) and n.name.startswith("test") for n in c.body)
            if has_test and not (set(base_names(c)) & FIXTURE_BASES):
                bad("상속", path, c.lineno, f"{c.name}은 {sorted(FIXTURE_BASES)} 중 하나를 상속해야 한다")
        src = path.read_text(encoding="utf-8")
        if "Case(" in src.replace("BaseCase(", "").replace("TreeCase(", "").replace("SeedCase(", "").replace(
                "EmptyCase(", "") and "run_cases" not in src:
            bad("케이스 표", path, 1, "Case를 쓰는데 run_cases를 부르지 않는다")


def main():
    if not TESTS.is_dir():
        print("[오류] tests/ 폴더가 없다")
        return 1
    defs = {}
    files = sorted(p for p in TESTS.rglob("*.py") if "__pycache__" not in p.parts)
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        check_file(path, tree)
        for n in tree.body:
            if isinstance(n, ast.FunctionDef) and not n.name.startswith(("test", "_")):
                defs.setdefault(n.name, []).append((path, n.lineno))
    for name, where in defs.items():
        if len(where) > 1:
            for path, line in where:
                locs = ", ".join(f"{p.relative_to(ROOT).as_posix()}:{ln}" for p, ln in where)
                bad("중복 구현", path, line, f"{name}() 가 여러 곳에 있다 ({locs})")
                break
    for p in problems:
        print(p)
    print(f"[요약] 파일 {len(files)}개 검사 · 위반 {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
