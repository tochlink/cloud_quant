"""停机 / 重启后影子子账本与回测同口径（qtw/downtime.py；#13 / #14 shadow.py、#25 stinkbid_shadow.py）。

1) 停机期间已到期的持仓：重启后第一笔可用价补平，记 overdue_exit + 计划到期 + 晚几根；
2) 超过宽限的触发不晚补开（不按更差价格入场），记 missed_downtime；宽限内照常；
3) 停机缺口（长于持有期，重算信号已不在）用官方 K 线补扫触发，只记录、不回填成交。"""
import math

import numpy as np
import pandas as pd
import pytest

from qtw import db, downtime as DT, shadow, stinkbid_shadow as SB
from qtw import settings as S

SYMS = ["ADAUSDT", "AVAXUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
T0 = pd.Timestamp("2026-11-01", tz="UTC")
HR = 3_600_000


# ---------------------------------------------------------------- 纯函数
def test_event_onsets_and_chaining():
    assert DT.event_onsets([0, 1, 1, 1, 0, 0, 1, 1], 3) == [1, 6]
    assert DT.event_onsets([1, 1, 1, 1, 1, 1, 1], 3) == [0, 3, 6]  # 首尾相接的段按 H 切开
    assert DT.event_onsets([0, -1, -1, 1, 1], 0) == [1, 3]


def test_entry_stale_and_overdue():
    assert not DT.entry_stale(0, 1 * HR + 5_000, HR)       # 触发那根刚收盘
    assert not DT.entry_stale(0, 2 * HR, HR)               # 晚 1 根（宽限内）
    assert DT.entry_stale(0, 2 * HR + 1, HR)               # 超过 1 根
    assert DT.overdue_info(10 * HR, 10 * HR - 1, HR) is None
    assert DT.overdue_info(10 * HR, 137 * HR, HR) == {"scheduled_exit_ms": 10 * HR, "overdue_bars": 127}


def test_record_missed_dedup_and_cap():
    b = {}
    assert DT.record_missed(b, {"symbol": "BTCUSDT", "trigger": "t1"})
    assert not DT.record_missed(b, {"symbol": "BTCUSDT", "trigger": "t1"})
    for i in range(DT.MISSED_KEEP + 5):
        DT.record_missed(b, {"symbol": "X", "trigger": i})
    assert len(b["missed"]) == DT.MISSED_KEEP and b["missed"][0]["kind"] == "missed_downtime"


# ---------------------------------------------------------------- #13 / #14 事件型影子
def _data(n, drops):
    t = pd.date_range(T0, periods=n, freq="h")
    fr = {}
    for k, s in enumerate(SYMS):
        c = np.full(n, 100.0) * (1 + 0.001 * np.sin(np.arange(n) + k))
        for d in drops:
            if d < n:
                c[d:] *= 0.85
        fr[s] = pd.DataFrame({"open_time": t, "open": c, "high": c * 1.001, "low": c * 0.999, "close": c, "volume": 1.0})
    return {"spot": fr, "perp": {s: d.copy() for s, d in fr.items()}}


def _at(i):
    return (T0 + pd.Timedelta(hours=i + 1, seconds=5)).isoformat().replace("+00:00", "Z")


@pytest.fixture()
def fresh(monkeypatch):
    monkeypatch.setattr(shadow, "_px", lambda venue, sym, market, fb: (float(fb), "bar_close"))
    for sid in ("capitulation_1h", "capitulation_dvol_1h"):
        shadow._BOOKS.pop(sid, None)
        shadow._ensure()
        db.execute("DELETE FROM shadow_books WHERE sid=?", (sid,))
    yield
    for sid in ("capitulation_1h", "capitulation_dvol_1h"):
        shadow._BOOKS.pop(sid, None)


def test_long_downtime_overdue_exit_recorded_and_gap_trigger_logged_not_traded(fresh):
    shadow.decide("capitulation_1h", _data(120, [119]), S.load(), _at(119))  # 准时入场，到期 11-07 00:00
    shadow._BOOKS.pop("capitulation_1h")  # 停机
    rows = {}
    # 停机 100 根：缺口里第 150 根有新触发，持有 24 根早已结束（重算信号已回到 0，旧代码看不到这次触发）
    ev = shadow.decide("capitulation_1h", _data(220, [119, 150]), S.load(), _at(219), rows=rows)
    b = shadow.book("capitulation_1h")
    assert b["last_decision"]["signals"]["BTCUSDT"] == 0
    assert not b["positions"] and len(rows["close"]) == 8 and not rows["open"]
    t = b["trades"][-1]
    assert t["overdue_exit"] is True and t["scheduled_exit"] == "2026-11-07T00:00:00Z" and t["overdue_bars"] == 220 - 144
    miss = [m for m in b["missed"] if m["symbol"] == "BTCUSDT"]
    assert len(miss) == 1 and miss[0]["kind"] == "missed_downtime"
    assert miss[0]["trigger"] == (T0 + pd.Timedelta(hours=150)).isoformat().replace("+00:00", "Z")
    assert miss[0]["late_bars"] == 219 - 150
    assert any("missed_downtime" in e for e in ev)
    assert "missed_downtime" in shadow.log_text("capitulation_1h", rows)
    # 再决策一次不重复记录
    shadow.decide("capitulation_1h", _data(221, [119, 150]), S.load(), _at(220))
    assert len([m for m in b["missed"] if m["symbol"] == "BTCUSDT"]) == 1


def test_on_time_operation_logs_no_missed(fresh):
    shadow.decide("capitulation_1h", _data(100, []), S.load(), _at(99))  # 首次决策：开账前的历史不算错过
    for i in range(100, 150):
        shadow.decide("capitulation_1h", _data(i + 1, [119]), S.load(), _at(i))
    b = shadow.book("capitulation_1h")
    assert not b.get("missed") and len(b["trades"]) == 8
    assert not any(t.get("overdue_exit") for t in b["trades"])


def test_first_decision_never_logs_history_as_missed(fresh):
    shadow.decide("capitulation_1h", _data(220, [119, 150]), S.load(), _at(219))
    assert not shadow.book("capitulation_1h").get("missed")


def test_trigger_within_grace_after_restart_is_entered(fresh):
    shadow.decide("capitulation_1h", _data(100, []), S.load(), _at(99))
    shadow._BOOKS.pop("capitulation_1h")
    rows = {}
    shadow.decide("capitulation_1h", _data(121, [119]), S.load(), _at(120), rows=rows)  # 触发后晚 1 根 = 宽限内
    b = shadow.book("capitulation_1h")
    assert len(rows["open"]) == 8 and not b.get("missed")
    rows = {}
    shadow._BOOKS.pop("capitulation_1h")
    db.execute("DELETE FROM shadow_books WHERE sid=?", ("capitulation_1h",))
    shadow.decide("capitulation_1h", _data(100, []), S.load(), _at(99))
    shadow.decide("capitulation_1h", _data(122, [119]), S.load(), _at(121), rows=rows)  # 晚 2 根 → 不补开，记 missed
    b = shadow.book("capitulation_1h")
    assert not rows["open"] and len(b["missed"]) == 8


# ---------------------------------------------------------------- #25 stinkbid 影子
H0 = 1_795_000_000_000 // HR * HR


def _cs(n, dip_at=()):
    """n 根官方 1h K 线 [ts, o, h, l, c]，dip_at 那几根最低价插针 −20%。"""
    out, c = [], 100.0
    for i in range(n):
        c *= math.exp(0.01 if i % 2 else -0.01)
        lo = c * (0.8 if i in dip_at else 0.999)
        out.append([H0 + i * HR, c, c * 1.001, lo, c])
    return out


def test_scan_missed_pure_and_busy_window():
    cs = _cs(250, dip_at=(200, 205, 220))
    hours = [H0 + i * HR for i in range(190, 240)]
    m = SB.scan_missed(cs, hours)
    assert [x["trigger"] for x in m] == [SB._iso_ms(H0 + 200 * HR), SB._iso_ms(H0 + 220 * HR)]  # 205 在 12h 持有期内
    assert all(x["low"] <= x["lim"] * (1 - SB.PEN) for x in m)
    assert SB.scan_missed(cs, hours, busy_until=H0 + 201 * HR)[0]["trigger"] == SB._iso_ms(H0 + 205 * HR)


def _restart_book(cs, prev_i):
    b = SB.new_book()
    SB.arm(b, H0 + prev_i * HR, {s: [r[4] for r in cs if r[0] < H0 + prev_i * HR] for s in ("BTCUSDT",)})
    return b


def test_new_hour_after_downtime_no_backfill_fill_only_missed(monkeypatch):
    cs = _cs(230, dip_at=(200, 220))
    monkeypatch.setattr(SB, "SYMBOLS", ("BTCUSDT",))
    monkeypatch.setattr(SB, "candles_live", lambda s: cs)
    b = _restart_book(cs, 200)  # 停机前挂在第 200 根的单；第 200 根插针穿价，但进程重启时已是第 230 根
    now = H0 + 230 * HR + 30_000
    opens = SB._new_hour(b, H0 + 230 * HR, now_ms=now)
    assert opens == [] and not b["positions"] and b["fees"] == 0.0
    assert [m["trigger"] for m in b["missed"]] == [SB._iso_ms(H0 + 200 * HR), SB._iso_ms(H0 + 220 * HR)]
    assert all(m["kind"] == "missed_downtime" for m in b["missed"])
    assert "BTCUSDT" in b["arm"]  # 本小时照常挂新单


def test_new_hour_on_time_still_backfills_from_official_low(monkeypatch):
    cs = _cs(250, dip_at=(200,))
    monkeypatch.setattr(SB, "SYMBOLS", ("BTCUSDT",))
    monkeypatch.setattr(SB, "candles_live", lambda s: cs[:201])
    b = _restart_book(cs, 200)
    opens = SB._new_hour(b, H0 + 201 * HR, now_ms=H0 + 201 * HR + 30_000)
    assert len(opens) == 1 and "BTCUSDT" in b["positions"] and not b.get("missed")


def test_stinkbid_overdue_exit_recorded():
    b = SB.new_book()
    cs = [r[4] for r in _cs(200)]
    SB.arm(b, H0, {"BTCUSDT": cs})
    lim = b["arm"]["BTCUSDT"]["lim"]
    SB.try_fill(b, "BTCUSDT", lim * 0.99, H0 + 60_000, "t")
    SB.step_exits(b, H0 + 12 * HR + 5_000, lambda v, s: lim)  # 准时：不算晚
    assert not b["trades"][-1].get("overdue_exit")
    SB.arm(b, H0 + 13 * HR, {"BTCUSDT": cs})
    SB.try_fill(b, "BTCUSDT", lim * 0.99, H0 + 13 * HR + 60_000, "t")
    SB.step_exits(b, H0 + (13 + 12 + 127) * HR + 5_000, lambda v, s: lim)  # 停机 127 根后重启：第一笔可用价补平
    t = b["trades"][-1]
    assert t["overdue_exit"] and t["overdue_bars"] == 127 and t["scheduled_exit"] == SB._iso_ms(H0 + 25 * HR)
    assert "晚 127 根离场" in t["exit_reason"]
