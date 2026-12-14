"""Wagtail 패키지 경로 호환 (한 곳에서만 가져온다).

Wagtail 3.0에서 `wagtail.core.*`가 `wagtail.*`로 옮겨졌다. 올릴 때 테스트가 이 이름 변경 때문에 깨지지 않게,
테스트 코드는 Wagtail의 모델을 **이 파일에서만** 가져온다. 이 파일 밖에서 `wagtail.core`를 직접 가져오지 않는다
(`tools/check_test_standard.py`가 검사한다).
"""
try:  # Wagtail >= 3.0
    from wagtail.models import Collection, Page, PageViewRestriction, Site
except ImportError:  # Wagtail 2.x
    from wagtail.core.models import Collection, Page, PageViewRestriction, Site

from wagtail.contrib.forms.models import FormSubmission
from wagtail.images.models import Image
try:  # Wagtail >= 5.0: 검색어 기록 모델이 search_promotions 앱으로 옮겨졌다(옛 위치는 6.0에서 제거)
    from wagtail.contrib.search_promotions.models import Query
except ImportError:  # Wagtail 2.x
    from wagtail.search.models import Query

__all__ = ["Collection", "FormSubmission", "Image", "Page", "PageViewRestriction", "Query", "Site"]
