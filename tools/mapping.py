"""기능 - 코드 - 테스트 매핑 공용 부품 (docs/CODE_MAP.md).

`impact.py`(변경 영향 선별)와 `check_map.py`(매핑 검사)가 함께 쓴다. 직접 실행하지 않는다.
원본: 기능 = docs/features.md, 기능-코드 = docs/code-map.json, 기능-테스트 = docs/test-map.md, 테스트 = tests/test_*.py
"""
import ast
import fnmatch
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
F_RE = re.compile(r"F-[A-Z]+-\d{3}")
T_RE = re.compile(r"T-[A-Z]+-\d{3}-[A-Z]+-\d{3}")


# ---------------------------------------------------------------- 글롭
def glob_regex(pattern):
    """`**`는 폴더를 넘고 `*`는 한 칸 안에서만 맞는 글롭을 정규식으로 바꾼다."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def matches(path, patterns):
    return any(glob_regex(p).match(path) for p in patterns)


# ---------------------------------------------------------------- 원본 읽기
def load_features():
    """{기능ID: 상태} — docs/features.md의 「기능 목록」 절"""
    out, inside = {}, False
    for line in (DOCS / "features.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = "기능 목록" in line
            continue
        if inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and F_RE.fullmatch(cells[0]):
                out[cells[0]] = cells[-1]
    return out


def load_code_map():
    return json.loads((DOCS / "code-map.json").read_text(encoding="utf-8"))


def load_test_map():
    """{테스트ID: [기능ID...]} — docs/test-map.md의 「매핑」 절"""
    out, inside = {}, False
    for line in (DOCS / "test-map.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = "매핑" in line
            continue
        if inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and T_RE.fullmatch(cells[0]):
                out[cells[0]] = F_RE.findall(cells[1]) if len(cells) > 1 else []
    return out


def scan_tests():
    """tests/test_*.py -> [{id, label, file, cls, name}]  (label은 Django 실행기에 넘기는 이름)"""
    found = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        src = path.read_text(encoding="utf-8")
        lines = src.split("\n")
        for cls in (n for n in ast.parse(src).body if isinstance(n, ast.ClassDef)):
            for fn in cls.body:
                if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test")):
                    continue
                tid, j = None, fn.lineno - 2
                while j >= 0 and lines[j].lstrip().startswith(("#", "@")):
                    m = T_RE.search(lines[j])
                    if m:
                        tid = m.group(0)
                    j -= 1
                found.append({"id": tid, "label": f"tests.{path.stem}.{cls.name}.{fn.name}",
                              "file": path.relative_to(ROOT).as_posix(), "cls": cls.name, "name": fn.name})
    return found


# ---------------------------------------------------------------- 매핑 계산
def expand(feature_patterns, features):
    """['F-HOME-*', 'F-API-001'] -> 실제 기능 ID 집합"""
    out = set()
    for p in feature_patterns:
        out.update(f for f in features if fnmatch.fnmatchcase(f, p))
    return out


def feature_tests(test_map):
    """{기능ID: [테스트ID...]}"""
    out = {}
    for tid, fids in test_map.items():
        for f in fids:
            out.setdefault(f, []).append(tid)
    return out


def classify(path, code_map):
    """파일 하나를 분류한다 -> {'kind': ignore|check_only|global|test_file|unit|unclassified, ...}"""
    for rule in code_map["check_only"]:      # ignore의 docs/** 보다 먼저 본다
        if matches(path, rule["files"]):
            return {"kind": "check_only", "run": rule["run"], "reason": rule["reason"]}
    for rule in code_map["ignore"]:
        if matches(path, rule["files"]):
            return {"kind": "ignore", "reason": rule["reason"]}
    for rule in code_map["global"]:
        if matches(path, rule["files"]):
            return {"kind": "global", "reason": rule["reason"]}
    if matches(path, code_map["test_files"]):
        return {"kind": "test_file"}
    units = [u for u in code_map["units"] if matches(path, u["files"])]
    if units:
        return {"kind": "unit", "units": units}
    return {"kind": "unclassified"}


# ---------------------------------------------------------------- git
def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def changed_files(base):
    """기준(base)과 지금 작업 폴더의 차이 + 아직 추적하지 않는 새 파일. 지운 파일도 포함한다."""
    names = set(git("diff", "--name-only", "--no-renames", base).splitlines())
    names |= set(git("ls-files", "--others", "--exclude-standard").splitlines())
    return sorted(n for n in names if n)


def all_files():
    """저장소의 모든 파일(추적 + 새 파일, git이 무시하는 것은 뺀다)"""
    names = set(git("ls-files").splitlines()) | set(git("ls-files", "--others", "--exclude-standard").splitlines())
    return sorted(n for n in names if n and (ROOT / n).exists())
