"""#30 / #31 赢家延长：准时到期时整篮浮盈 > 0 → 再持有 win_ext 根（只一次）；浮盈 ≤ 0 / 停机晚到 → 照常到期平仓。"""
import numpy as np
import pandas as pd
import pytest

from qtw import db, shadow
from qtw import settings as S
from qtw import strategies as R
from tests.test_shadow_hold_expiry import _data, _at

SIDS = ("capitulation_1h_wext", "capitulation_dvol_1h_wext", "capitulation_1h")


@pytest.fixture()
def fresh(monkeypatch):
    monkeypatch.setattr(shadow, "_px", lambda venue, sym, market, fb: (float(fb), "bar_close"))
    for sid in SIDS:
        shadow._BOOKS.pop(sid, None)
        shadow._ensure()
        db.execute("DELETE FROM shadow_books WHERE sid=?", (sid,))
    yield
    for sid in SIDS:
        shadow._BOOKS.pop(sid, None)


def _drift(d, start, pct):
    """从第 start 根起所有币收盘 / 开高低整体乘 (1+pct)（制造到期时浮盈 / 浮亏）。"""
    for m in ("spot", "perp"):
        for s, df in d[m].items():
            for k in ("open", "high", "low", "close"):
                v = df[k].to_numpy(copy=True)
                v[start:] *= 1 + pct
                df[k] = v
    return d


def test_registry_same_signal_as_13_14():
    a, b = R.BY_ID["capitulation_1h_wext"], R.BY_ID["capitulation_1h"]
    assert a["params"] == b["params"] and a["signal"] is b["signal"] and a["win_ext"] == 12
    c, d = R.BY_ID["capitulation_dvol_1h_wext"], R.BY_ID["capitulation_dvol_1h"]
    assert c["params"] == d["params"] and c["signal"] is d["signal"] and c["win_ext"] == 12
    assert R.is_event("capitulation_1h_wext") and R.VERDICTS["capitulation_dvol_1h_wext"]["status"] == "观察"
    assert "win_ext" not in b and "win_ext" not in d  # #13 / #14 本身不变


def test_winner_extended_once_then_exits(fresh):
    sid = "capitulation_1h_wext"
    shadow.decide(sid, _data(120, [119]), S.load(), _at(119))
    b = shadow.book(sid)
    assert b["positions"]["BTCUSDT"]["expires_at"] == "2026-11-07T00:00:00Z"
    ev = shadow.decide(sid, _drift(_data(144, [119]), 130, 0.05), S.load(), _at(143))  # 到期那根：篮子 +5%
    assert len(b["positions"]) == 8 and any("赢家延长" in e for e in ev)
    p = b["positions"]["BTCUSDT"]
    assert p["expires_at"] == "2026-11-07T12:00:00Z" and p["win_ext_from"] == "2026-11-07T00:00:00Z" and p["win_ext_cum"] > 0.04
    shadow._BOOKS.pop(sid)  # 重启后延长到期保留
    b = shadow.book(sid)
    shadow.decide(sid, _drift(_data(155, [119]), 130, 0.05), S.load(), _at(154))
    assert len(b["positions"]) == 8
    rows = {}
    shadow.decide(sid, _drift(_data(156, [119]), 130, 0.05), S.load(), _at(155), rows=rows)  # 11-07 12:00 收盘 → 平
    assert not b["positions"] and len(rows["close"]) == 8
    assert all(t["win_ext_from"] == "2026-11-07T00:00:00Z" for t in b["trades"])


def test_loser_exits_on_schedule(fresh):
    sid = "capitulation_1h_wext"
    shadow.decide(sid, _data(120, [119]), S.load(), _at(119))
    rows = {}
    shadow.decide(sid, _drift(_data(144, [119]), 130, -0.03), S.load(), _at(143), rows=rows)
    b = shadow.book(sid)
    assert not b["positions"] and len(rows["close"]) == 8 and b["last_win_ext"]["extended"] is False


def test_overdue_after_downtime_not_extended(fresh):
    sid = "capitulation_1h_wext"
    shadow.decide(sid, _data(120, [119]), S.load(), _at(119))
    shadow._BOOKS.pop(sid)
    rows = {}
    shadow.decide(sid, _drift(_data(150, [119]), 130, 0.05), S.load(), _at(149), rows=rows)  # 晚 6 根
    b = shadow.book(sid)
    assert not b["positions"] and len(rows["close"]) == 8 and all(t.get("overdue_exit") for t in b["trades"])


def test_plain_13_unaffected_by_winner(fresh):
    shadow.decide("capitulation_1h", _data(120, [119]), S.load(), _at(119))
    rows = {}
    shadow.decide("capitulation_1h", _drift(_data(144, [119]), 130, 0.05), S.load(), _at(143), rows=rows)
    assert not shadow.book("capitulation_1h")["positions"] and len(rows["close"]) == 8
