"""기능 ID 표시 데코레이터와 시각 고정(FX-CLOCK)."""
import contextlib
import datetime as _dt
from unittest import mock


def feature(*feature_ids):
    """테스트가 검증하는 기능 ID를 붙인다. `tools/check_ids.py`가 이 줄을 읽는다."""
    def deco(fn):
        fn.feature_ids = tuple(feature_ids)
        return fn
    return deco


class _FrozenDateTime(_dt.datetime):
    _fixed = None

    @classmethod
    def now(cls, tz=None):
        return cls._fixed


@contextlib.contextmanager
def frozen_now(year, month, day, hour=0, minute=0, second=0):
    """FX-CLOCK: 지점의 영업 판정이 읽는 현재 시각을 고정한다 (locations/models.py가 `datetime.now()`를 쓴다)."""
    _FrozenDateTime._fixed = _dt.datetime(year, month, day, hour, minute, second)
    with mock.patch("bakerydemo.locations.models.datetime", _FrozenDateTime):
        yield
