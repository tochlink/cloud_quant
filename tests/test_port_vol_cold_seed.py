"""可选 strategy.port_vol_cold_seed（默认关闭）：冷启动账本自身收盘权益不足 lookback+1 根时，用同代码连续回测的
收盘权益补足组合波动率历史，让 k 与回测一致；默认关闭时行为不变（k = 1）。"""
import numpy as np

from qtw import engine as E, settings as S, warmstart as WS
from qtw.strategy import port_vol_factor


class BK:
    def __init__(self, led, eq=1000.0):
        self._led, self._eq = led, eq
    def ledger(self): return self._led
    def equity(self): return self._eq
    def _q(self, *a): return []


def _led(vals):
    return [{"time": f"2026-01-{1 + i // 6:02d}T{(i % 6) * 4:02d}:00:00Z", "equity_usdt": float(v)} for i, v in enumerate(vals)]


CURVE = list(2000.0 * np.cumprod(1 + np.random.default_rng(3).normal(0, 0.02, 600)))


def _cfg(on):
    c = S._merge(S.DEFAULTS, {})
    c["strategy"].update(port_vol_target=0.3, port_vol_lookback=180, port_vol_cold_seed=on)
    return c


def test_default_off_and_env(monkeypatch):
    monkeypatch.delenv("QTW_PORT_VOL_COLD_SEED", raising=False)
    assert S.DEFAULTS["strategy"]["port_vol_cold_seed"] is False
    assert S.load()["strategy"]["port_vol_cold_seed"] is False
    monkeypatch.setenv("QTW_PORT_VOL_COLD_SEED", "1")
    assert S.load()["strategy"]["port_vol_cold_seed"] is True


def test_tail_alignment():
    own = [1000.0, 1010.0, 1005.0]
    t = E.cold_seed_tail(CURVE, own, 180, 999.0)
    assert len(t) == 181 - 3 and abs(t[-1] - 1000.0) < 1e-9  # 接缝：最后一根 = 账本第一根
    base = CURVE[:-3]
    assert np.allclose(np.diff(t) / np.array(t[:-1]), np.diff(base[-178:]) / np.array(base[-178:-1]))  # 收益不变
    t0 = E.cold_seed_tail(CURVE, [], 180, 999.0)
    assert len(t0) == 181 and abs(t0[-1] - 999.0) < 1e-9
    assert E.cold_seed_tail(CURVE, [1.0] * 181, 180, 1.0) == [] and E.cold_seed_tail([], [], 180, 1.0) == []


def test_off_keeps_k1_on_matches_backtest(monkeypatch):
    calls = []
    def fake(cfg, bars=WS.DEFAULT_BARS):
        calls.append(cfg["strategy"]["port_vol_cold_seed"])
        return {"equity_curve": CURVE[-WS.SEED_BARS:]}
    monkeypatch.setattr(WS, "backtest_state", fake)
    E._COLD_SEED_CACHE.clear()
    bk = BK([])
    assert E.vol_scaled_cfg(_cfg(False), bk)["_pv_k"] == 1.0 and calls == []  # 默认关：不回测、k = 1
    k_bt = port_vol_factor(CURVE, 0.3, 180, 2190)
    on = E.vol_scaled_cfg(_cfg(True), bk)
    assert k_bt < 1.0 and abs(on["_pv_k"] - k_bt) < 1e-9
    assert abs(on["risk"]["max_risk_per_trade"] - S.DEFAULTS["risk"]["max_risk_per_trade"] * k_bt) < 1e-12
    E.vol_scaled_cfg(_cfg(True), bk)
    assert calls == [False]  # 同一根 K 线只回测一次；回测本身不递归补历史


def test_full_own_history_ignores_seed_and_failure_falls_back(monkeypatch):
    own = list(1000 * np.cumprod(1 + np.random.default_rng(4).normal(0, 0.01, 200)))
    def boom(cfg, bars=WS.DEFAULT_BARS):
        raise RuntimeError("no data")
    monkeypatch.setattr(WS, "backtest_state", boom)
    E._COLD_SEED_CACHE.clear()
    full = E.vol_scaled_cfg(_cfg(True), BK(_led(own)))["_pv_k"]
    assert full == E.vol_scaled_cfg(_cfg(False), BK(_led(own)))["_pv_k"]  # 自身历史足够：开关无影响
    assert E.vol_scaled_cfg(_cfg(True), BK(_led(own[:20])))["_pv_k"] == 1.0  # 回测失败：k 按原规则
