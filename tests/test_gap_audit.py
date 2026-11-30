"""历史停机缺口止损补审（engine.gap_audit，strategy.gap_audit 默认关）。

场景来自 2026-11-30 纸面 vs 回测对账（docs/paper_vs_backtest_20261130.md）：8788/8789/8792 在 2026-11-23 13:55:59 →
11-27 14:48:49 UTC 停机（paper_ledger 空档 96.9 小时），SOL / XRP 空单在 11-23 14:00 UTC 官方 1h 最高价越过止损；
那次停机在 sweep_gap_stops 上线前已结束，之后的重启只补扫「最后一次标记 → 现在」，永远看不到这段。
"""
import pandas as pd
import pytest

from qtw import engine
from tests.test_gap_stop_sweep import CFG, MS, _bars, _book, wired  # noqa: F401  (fixture)

NOW = pd.Timestamp("2026-11-30T13:40:00Z")
ON = {**CFG, "strategy": {"gap_audit": True}}


def _ledger(b, times):
    for t in times:
        b.conn.execute("INSERT INTO paper_ledger(time, equity_usdt, realized_usdt, unrealized_usdt, cash_free_usdt, gross_exposure_usdt,"
                       " net_exposure_usdt, positions, note) VALUES (?,?,?,?,?,?,?,?,?)", (t, 1000, 1000, 0, 1000, 0, 0, 1, "t"))
    b.conn.commit()


ALIVE = (["2026-11-23T13:05:00Z", "2026-11-23T13:31:10Z", "2026-11-23T13:55:59Z"]   # 之后停机 96.9 h
         + [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in pd.date_range("2026-11-27T14:48:49Z", "2026-11-30T13:30:00Z", freq="20min")])


def _bars_now(**k):
    df = _bars(**k)
    t = pd.date_range("2026-11-27T14:00:00Z", "2026-11-30T12:00:00Z", freq="1h")
    tail = pd.DataFrame({"open_time": t, "open": 61400.0, "high": 61900.0, "low": 61000.0, "close": 61400.0, "volume": 1.0})
    return pd.concat([df, tail[tail.open_time > df.open_time.max()]], ignore_index=True)


@pytest.fixture(autouse=True)
def _reset_audit(monkeypatch):
    monkeypatch.delitem(engine._ALIVE, "audited", raising=False)
    yield
    engine._ALIVE.pop("audited", None)


def test_offline_gaps_from_ledger(tmp_path, wired):
    b = _book(tmp_path)
    _ledger(b, ALIVE)
    g = engine.ledger_offline_gaps(b, MS(NOW))
    assert (MS("2026-11-23T13:55:59Z"), MS("2026-11-27T14:48:49Z")) in g
    assert all(bb - a >= 3600_000 for a, bb in g)
    assert (MS("2026-11-23T13:31:10Z"), MS("2026-11-23T13:55:59Z")) not in g   # 25 分钟：运行中正常间隔


def test_default_off_does_nothing(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat())
    _ledger(b, ALIVE)
    called = []
    assert engine.gap_audit(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: called.append(a) or _bars_now()) == []
    assert engine.gap_audit({**CFG, "strategy": {"gap_audit": False}}, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars_now()) == []
    assert "BTCUSDT" in b.positions and not called and not wired


def test_restart_sweep_misses_old_gap_but_audit_closes_and_locks(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat())   # 重启时最后标记 = 刚才：sweep 看不到 11-23 那次停机
    _ledger(b, ALIVE)
    assert engine.sweep_gap_stops(CFG, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars_now()) == []
    assert "BTCUSDT" in b.positions
    ev = []
    new = engine.gap_audit(ON, b, ev, now_ms=MS(NOW), fetch=lambda *a: _bars_now())
    assert len(new) == 1 and new == ev and "历史停机缺口补审" in new[0] and "64570" in new[0] and "2026-11-23T13:55:59Z" in new[0]
    assert "BTCUSDT" not in b.positions and b.blocks["BTCUSDT"] == -1
    f = b.conn.execute("select reason, price from paper_fills where action='close'").fetchone()
    assert f[0] == "ATR止损" and f[1] == pytest.approx(59534.5)   # 当前实时价成交，不回填止损价
    assert wired and wired[0][3] == "close_short"


def test_runs_once_per_process(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat())
    _ledger(b, ALIVE)
    called = []
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: called.append(a) or _bars_now(hi=64000.0)) == []
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: called.append(a) or _bars_now()) == []
    assert len(called) == 1 and "BTCUSDT" in b.positions


def test_spike_while_alive_or_before_entry_is_ignored(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat())
    _ledger(b, ALIVE)
    # 11-28 05:00 那根在运行段内（运行中由实时止损负责）：补审不碰
    alive_spike = _bars_now(spike_at=None)
    alive_spike.loc[alive_spike.open_time == pd.Timestamp("2026-11-28T05:00:00Z"), "high"] = 64570.0
    assert (alive_spike.high >= 64570.0).sum() == 1
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: alive_spike) == []
    engine._ALIVE.pop("audited", None)
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars_now(spike_at="2026-11-23T11:00:00Z")) == []
    assert "BTCUSDT" in b.positions


def test_be_moved_uses_initial_stop(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat(), stop=60000.0)   # 保本后止损已移到 60000（比初始更紧）
    p = b.positions["BTCUSDT"]
    p.be_moved, p.init_stop = True, 64204.4
    _ledger(b, ALIVE)
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars_now(hi=62000.0)) == []   # 只越过保本价，不判
    engine._ALIVE.pop("audited", None)
    new = engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=lambda *a: _bars_now())
    assert len(new) == 1 and "保本止损" in new[0]


def test_fetch_failure_fails_open(tmp_path, wired):
    b = _book(tmp_path, mark_time=NOW.isoformat())
    _ledger(b, ALIVE)

    def boom(*a):
        raise RuntimeError("offline")
    assert engine.gap_audit(ON, b, [], now_ms=MS(NOW), fetch=boom) == []
    assert "BTCUSDT" in b.positions and not wired


def test_setting_default_and_env(monkeypatch):
    from qtw import settings as S
    assert S.DEFAULTS["strategy"]["gap_audit"] is False
    assert S.validate(S._merge(S.DEFAULTS, {"strategy": {"gap_audit": "1"}}))["strategy"]["gap_audit"] is True
