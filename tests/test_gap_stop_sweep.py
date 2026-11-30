"""停机缺口止损补扫：停机 / 停摆期间官方 K 线已越过 ATR 止损 → 恢复后按当前实时价补平并锁定（与回测同一状态）。
来源：2026-11-29 纸面 vs 回测对账（docs/paper_vs_backtest_20261129.md）。"""
from datetime import datetime, timezone

import pandas as pd
import pytest

from qtw import db, engine
from qtw.market.base import Quote
from qtw.paper import PaperBook

CFG = {"venue": "okx", "risk": {"starting_equity_usdt": 1000}, "fees": {"taker_bps": 4},
       "live": {"mode": "paper", "live_enabled": False, "okx_demo": True, "gate_testnet": True, "confirm_phrase": ""}}
T0 = pd.Timestamp("2026-11-23T13:00:00Z")          # 入场 / 最后活跃
NOW = pd.Timestamp("2026-11-27T14:48:00Z")         # 恢复
MS = lambda t: int(pd.Timestamp(t).timestamp() * 1000)  # noqa: E731


def _q(sym, market, price):
    return Quote(venue="okx", symbol=sym, market=market, price=price, kind="mark" if market == "perp" else "last",
                 ts=datetime.now(timezone.utc), data_source="okx_public_ws", source_host="ws.okx.com")


def _book(tmp_path, side="short", stop=64204.4, mark_time="2026-11-23T13:55:59Z"):
    b = PaperBook(1000, 4, conn=db.connect(tmp_path / "gap.sqlite"))
    b.open(symbol="BTCUSDT", market="perp", side=side, qty=0.0025, price=60714.0, price_kind="mark", stop=stop,
           signal_bar="x", reason="t", venue="okx", data_source="okx_public_ws", price_time=T0.isoformat())
    b.positions["BTCUSDT"].entry_time = T0.strftime("%Y-%m-%dT%H:%M:%SZ")
    b.mark("BTCUSDT", 61400.0, mark_time, "okx_public_ws")
    return b


def _bars(spike_at="2026-11-23T14:00:00Z", hi=64570.0, lo=None):
    t = pd.date_range("2026-11-23T10:00:00Z", "2026-11-27T13:00:00Z", freq="1h")
    df = pd.DataFrame({"open_time": t, "open": 61400.0, "high": 61900.0, "low": 61000.0, "close": 61400.0, "volume": 1.0})
    if spike_at is not None:
        k = df.index[df.open_time == pd.Timestamp(spike_at)][0]
        if hi is not None:
            df.loc[k, "high"] = hi
        if lo is not None:
            df.loc[k, "low"] = lo
    return df


@pytest.fixture
def wired(monkeypatch):
    routed = []
    monkeypatch.setattr(engine, "_quote", lambda v, s, m: (59534.5, "mark", _q(s, m, 59534.5)))
    monkeypatch.setattr(engine, "_route", lambda *a, **k: routed.append(a))
    monkeypatch.setattr(engine, "export_paper_csv", lambda cfg: None)
    return routed


def test_short_stop_crossed_in_gap_is_closed_at_live_price_and_locked(tmp_path, wired):
    b = _book(tmp_path)
    ev = []
    new = engine.sweep_gap_stops(CFG, b, ev, now_ms=MS(NOW), fetch=lambda *a: _bars())
    assert "BTCUSDT" not in b.positions and b.blocks["BTCUSDT"] == -1
    assert len(new) == 1 and new == ev and "停机缺口补平" in new[0] and "64570" in new[0] and "64204.4" in new[0]
    f = b.conn.execute("select reason, price from paper_fills where action='close'").fetchone()
    assert f[0] == "ATR止损" and f[1] == pytest.approx(59534.5)   # 止损锁按 ATR止损 识别；成交价 = 当前实时价，不伪造止损价成交
    assert wired and wired[0][3] == "close_short"
    assert engine._ALIVE["ms"] == MS(NOW)


def test_not_crossed_keeps_position(tmp_path, wired):
    b = _book(tmp_path)
    assert engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars(hi=64000.0)) == []
    assert "BTCUSDT" in b.positions and not wired


def test_short_gap_does_not_fetch(tmp_path, wired):
    b = _book(tmp_path, mark_time=(NOW - pd.Timedelta(minutes=5)).isoformat())
    called = []
    assert engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: called.append(a) or _bars()) == []
    assert not called and "BTCUSDT" in b.positions


def test_bars_before_gap_or_entry_are_ignored(tmp_path, wired):
    b = _book(tmp_path)
    # 尖峰在入场 / 缺口起点之前（11:00–12:00 那根，结束于 12:00 < 13:00 入场）：不算
    assert engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars(spike_at="2026-11-23T11:00:00Z")) == []
    assert "BTCUSDT" in b.positions


def test_long_stop_uses_low(tmp_path, wired):
    b = _book(tmp_path, side="long", stop=58000.0)
    new = engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars(spike_at="2026-11-25T03:00:00Z", hi=None, lo=57900.0))
    assert len(new) == 1 and "最低 57900" in new[0] and b.blocks["BTCUSDT"] == 1


def test_fetch_failure_fails_open(tmp_path, wired):
    b = _book(tmp_path)

    def boom(*a):
        raise RuntimeError("offline")
    assert engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=boom) == []
    assert "BTCUSDT" in b.positions and not wired


def test_in_memory_alive_beats_fresh_ws_marks(tmp_path, wired, monkeypatch):
    """进程没重启、只是停摆（box 暂停）：恢复后 WS 先把 mark_time 刷新成现在，补扫仍按内存里的最后活跃时间算缺口。"""
    b = _book(tmp_path, mark_time=NOW.isoformat())
    engine._ALIVE["ms"] = MS("2026-11-23T13:55:59Z")
    assert len(engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars())) == 1


def test_poll_stops_runs_sweep(tmp_path, wired, monkeypatch):
    b = _book(tmp_path)
    monkeypatch.setattr(engine, "_BOOK", b)
    monkeypatch.setattr(engine, "_MARK", {"venue": "okx", "dirty": False})
    monkeypatch.setattr(engine, "_gap_candles", lambda *a, **k: _bars())
    ev = engine.poll_stops(CFG)
    assert len(ev) == 1 and "停机缺口补平" in ev[0] and "BTCUSDT" not in b.positions
