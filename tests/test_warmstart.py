"""可选纸面热启动（qtw/warmstart.py，默认关闭）：回测持仓按权益缩放、沿用回测止损；只写仍有效的止损锁；只做一次。"""
import os
from types import SimpleNamespace

from qtw import db, settings as S, warmstart as WS
from qtw.paper import PaperBook
from qtw.timeutil import utcnow

STATE = {"as_of": "2026-11-29T20:00:00+00:00", "equity": 2000.0, "summary": {}, "data_errors": {},
         "open": [{"symbol": "BTCUSDT", "market": "perp", "side": "short", "qty": 0.02, "stop_price": 120000.0,
                   "init_stop": 125000.0, "tp_done": False, "be_moved": False, "entry_time": "2026-10-10T12:00:00+00:00",
                   "entry_price": 115000.0, "exit_price": 90000.0},
                  {"symbol": "SOLUSDT", "market": "perp", "side": "short", "qty": 4.0, "stop_price": 130.0,
                   "init_stop": 210.0, "tp_done": False, "be_moved": False, "entry_time": "2026-10-11T00:00:00+00:00",
                   "entry_price": 190.0, "exit_price": 128.0}],
         "blocked": {"ETHUSDT": -1, "XRPUSDT": -1}, "equity_curve": [1900.0, 2000.0]}


def test_default_off_and_env(monkeypatch):
    monkeypatch.delenv("QTW_PAPER_WARM_START", raising=False)
    assert S.DEFAULTS["strategy"]["paper_warm_start"] is False
    assert not WS.enabled(S.load())
    monkeypatch.setenv("QTW_PAPER_WARM_START", "1")
    assert WS.enabled(S.load())


def test_plan_scales_and_keeps_stops():
    p = WS.plan(STATE, 1000.0, {"BTCUSDT": 91000.0, "SOLUSDT": 131.0}, {"ETHUSDT": -1, "XRPUSDT": 0})
    assert p["scale"] == 0.5
    (b,) = p["positions"]  # SOL 当前价已越过回测止损 130 → 不开
    assert b["symbol"] == "BTCUSDT" and abs(b["qty"] - 0.01) < 1e-12 and b["stop"] == 120000.0 and b["init_stop"] == 125000.0
    assert p["skipped"][0][0] == "SOLUSDT"
    assert p["blocks"] == {"ETHUSDT": -1}  # XRP 信号已变 → 锁不再有效


def test_apply_once(tmp_path, monkeypatch):
    bk = PaperBook(1000, 5.1, conn=db.connect(tmp_path / "w.sqlite"))
    assert WS.pending(bk)
    monkeypatch.setattr(WS, "backtest_state", lambda cfg, bars=WS.DEFAULT_BARS: STATE)
    q = SimpleNamespace(data_source="test", ts=utcnow())
    quote = lambda venue, s, m: ({"BTCUSDT": 91000.0, "SOLUSDT": 100.0}[s], "mark", q)  # noqa: E731
    cfg = {**S.DEFAULTS, "venue": "okx", "risk": {**S.DEFAULTS["risk"], "perp_leverage": 1}}
    ev = WS.apply(cfg, bk, {"ETHUSDT": {"signal": -1}, "XRPUSDT": {"signal": -1}}, quote, lambda c, s, m, qty, px: qty)
    assert set(bk.positions) == {"BTCUSDT", "SOLUSDT"}
    p = bk.positions["BTCUSDT"]
    assert p.stop_price == 120000.0 and p.init_stop == 125000.0 and p.entry_price == 91000.0 and abs(p.qty - 0.01) < 1e-12
    assert bk.blocks == {"ETHUSDT": -1, "XRPUSDT": -1}
    assert any("热启动" in e for e in ev)
    assert not WS.pending(bk)
    assert not WS.pending(PaperBook(1000, 5.1, conn=db.connect(tmp_path / "w.sqlite")))  # 重启后不再做


def test_vol_target_seed(tmp_path, monkeypatch):
    """热启动账本的组合波动率目标用回测权益历史（缩放后）接在自己的历史前面；普通账本 seed 为空、k 不变。"""
    import numpy as np
    from qtw import engine
    rng = np.random.default_rng(0)
    curve = list(2000.0 * np.cumprod(1 + rng.normal(0, 0.02, 400)))
    bk = PaperBook(1000, 5.1, conn=db.connect(tmp_path / "v.sqlite"))
    cfg = {**S.DEFAULTS, "strategy": {**S.DEFAULTS["strategy"], "port_vol_target": 0.3, "port_vol_lookback": 180}}
    assert WS.seed_equity(bk) == [] and engine.vol_scaled_cfg(cfg, bk)["_pv_k"] == 1.0  # 冷启动：历史不足 → k = 1
    st = {**STATE, "open": [], "blocked": {}, "equity": curve[-1], "equity_curve": curve}
    monkeypatch.setattr(WS, "backtest_state", lambda cfg, bars=WS.DEFAULT_BARS: st)
    WS.apply(cfg, bk, {}, lambda *a: None, lambda *a: 0.0)
    seed = WS.seed_equity(bk)
    assert len(seed) == 400 and abs(seed[-1] - 1000.0) < 1e-3
    from qtw.strategy import port_vol_factor
    k_bt = port_vol_factor(curve, 0.3, 180, 2190)
    assert k_bt < 1.0 and abs(engine.vol_scaled_cfg(cfg, bk)["_pv_k"] - k_bt) < 0.02
