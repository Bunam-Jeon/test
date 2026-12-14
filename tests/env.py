"""FX-ENV: 테스트 실행 환경 (docs/TEST_STANDARD.md 3-1).

- 실행 위치를 저장소 루트로 고정한다. 템플릿 폴더 설정이 상대경로라서 루트가 아니면 템플릿을 못 찾는다(S-08).
- 미디어 폴더는 프로세스마다 새 임시 폴더를 쓴다. 저장소의 `bakerydemo/media/`는 건드리지 않는다.
"""
import atexit
import os
import shutil
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_FILE = REPO_ROOT / "bakerydemo" / "base" / "fixtures" / "bakerydemo.json"

os.chdir(REPO_ROOT)

MEDIA_DIR = tempfile.mkdtemp(prefix="bakerydemo-test-media-")
atexit.register(shutil.rmtree, MEDIA_DIR, ignore_errors=True)

# 초기 데이터(FX-SEED)가 만드는 사이트 값. FX-TREE도 같은 값을 쓴다(주소 기대값이 둘에서 같아진다).
SITE_HOST = "127.0.0.1"
SITE_PORT = 8000
SITE_ORIGIN = f"http://{SITE_HOST}:{SITE_PORT}"
