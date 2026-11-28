"""波动反馈（杠杆效应）方向闸门（可选，默认关）：rho = corr(前一天收益, 随后一天绝对收益路径) 的 W 根相关 + window 根因果分位
与研究同口径、不看未来、历史不足 / 数据过旧失败开放、align（p ≤ q 拦新开多、p ≥ 1−q 拦新开空）、逐币回测接入、设置校验与环境变量。"""
import numpy as np
import pandas as pd
import pytest

from qtw import settings as S
from qtw import volfb_gate as G

BAR = 4 * 3_600_000


def _frame(T=900, start="2025-01-01", seed=0):
    rng = np.random.default_rng(seed)
    t = pd.date_range(start, periods=T, freq="4h", tz="UTC")
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, T)))
    return pd.DataFrame({"open_time": t, "close_time": t + pd.Timedelta(hours=4), "open": c, "high": c * 1.002,
                         "low": c * 0.998, "close": c, "volume": 1.0})


def _st(**kw):
    st = {"volfb_gate_enabled": True, "volfb_gate_w": 60, "volfb_gate_q": 0.2, "volfb_gate_window": 200}
    st.update(kw)
    return st


def test_rho_and_pct_match_explicit_formula():
    fr = _frame()
    t, rho, p = G.pct_series(fr, 60, 200)
    r = np.r_[np.nan, np.diff(np.log(fr["close"].to_numpy()))]
    n = len(r)
    x = np.full(n, np.nan); y = np.full(n, np.nan)
    for s in range(12, n):
        x[s] = r[s - 11:s - 5].sum()
        y[s] = np.abs(r[s - 5:s + 1]).sum()
    ref = np.full(n, np.nan)
    for i in range(n):
        a, b = x[i - 59:i + 1], y[i - 59:i + 1]
        if i >= 59 and np.isfinite(a).all() and np.isfinite(b).all():
            ref[i] = np.corrcoef(a, b)[0, 1]
    m = np.isfinite(ref)
    assert np.array_equal(m, np.isfinite(rho)) and np.allclose(rho[m], ref[m])
    pref = np.full(n, np.nan)
    for i in range(200, n):
        w = rho[i - 200:i]
        if np.isfinite(w).all() and np.isfinite(rho[i]):
            pref[i] = (w < rho[i]).mean()
    mp = np.isfinite(pref)
    assert mp.sum() > 100 and np.array_equal(mp, np.isfinite(p)) and np.allclose(p[mp], pref[mp])


def test_no_lookahead_future_bars_do_not_change_past():
    fr = _frame()
    _, _, p1 = G.pct_series(fr, 60, 200)
    fr2 = fr.copy()
    fr2.loc[700:, "close"] *= np.exp(np.cumsum(np.r_[0.0, np.full(len(fr2) - 701, 0.03)]))
    _, _, p2 = G.pct_series(fr2, 60, 200)
    assert np.allclose(p1[:700], p2[:700], equal_nan=True)
    assert not np.allclose(p1[700:], p2[700:], equal_nan=True)


def test_align_masks_disabled_and_fail_open():
    fr = _frame()
    t, _, p = G.pct_series(fr, 60, 200)
    bl, bs, pv = G.block_mask(_st(), t, fr)
    m = np.isfinite(p)
    assert np.allclose(pv[m], p[m])
    assert np.array_equal(bl, m & (p <= 0.2 + 1e-12)) and np.array_equal(bs, m & (p >= 0.8 - 1e-12))
    assert bl.any() and bs.any() and not (bl & bs).any()
    z1, z2, zp = G.block_mask(_st(volfb_gate_enabled=False), t, fr)
    assert not z1.any() and not z2.any() and np.isnan(zp).all()
    late = np.array([int(t[-1]) + 3 * BAR], dtype="int64")
    a, b, c = G.block_mask(_st(), late, fr)
    assert np.isnan(c).all() and not a.any() and not b.any()
    a, b, c = G.block_mask(_st(), t, fr.iloc[:100])
    assert not a.any() and not b.any()
    assert G.state(_st(), None, int(t[-1]))["fail_open"].startswith("缺少")
    s = G.state(_st(), fr, int(t[-1]))
    assert s["pct"] is not None and s["rho"] is not None and s["fail_open"] == ""
    s = G.state(_st(), fr.iloc[:100], int(fr["open_time"].iloc[99].value // 1_000_000))
    assert s["pct"] is None and s["fail_open"] and s["block_long"] is False
    d = G.block_mask(_st(), pd.to_datetime(t, unit="ms", utc=True), fr)[2]
    assert np.allclose(d, pv, equal_nan=True)


def test_settings_defaults_validation_and_env(monkeypatch):
    st = S.validate(S._merge(S.DEFAULTS, {}))["strategy"]
    assert st["volfb_gate_enabled"] is False and S.DEFAULTS["strategy"]["volfb_gate_enabled"] is False
    assert (st["volfb_gate_w"], st["volfb_gate_q"], st["volfb_gate_window"]) == (90, 0.2, 540)
    for k, v in (("volfb_gate_w", 5), ("volfb_gate_w", 5000), ("volfb_gate_q", 0.6), ("volfb_gate_window", 10)):
        with pytest.raises(ValueError):
            S.validate(S._merge(S.DEFAULTS, {"strategy": {k: v}}))
    monkeypatch.setenv("QTW_VOLFB_GATE", "1")
    assert S.load()["strategy"]["volfb_gate_enabled"] is True
    assert G.need_bars(S.load()["strategy"]) == 90 + 540 + 12 + 10


def test_backtest_per_coin_gate_delays_long_entry_like_engine_function():
    from qtw.backtest import run_backtest
    fr = _frame()
    F = {"spot": {"ETHUSDT": fr.copy()}, "perp": {"ETHUSDT": fr.copy()}}
    t = fr["open_time"].dt.as_unit("ms").astype("int64").to_numpy()

    def cfg(on):
        x = S._merge(S.DEFAULTS, {"symbols": ["ETHUSDT"]})
        x["strategy"].update(fast_ma=5, slow_ma=10, trend_ma=0, btc_regime_ma=0, port_vol_target=0, name_vol_target=0,
                             volfb_gate_enabled=on, volfb_gate_w=60, volfb_gate_window=200)
        x["strategy"]["atr_stop_mult"] = 500.0
        return x

    bl, bs, _ = G.block_mask(cfg(True)["strategy"], t, fr)
    k = int(np.flatnonzero(bl[400:])[0]) + 400  # 信号从一根被拦的 K 线开始
    j = int(np.flatnonzero(~bl[k:])[0]) + k      # 第一根不拦的信号 K 线

    def sig(ind, idx, syms):
        a = np.zeros(len(idx), dtype=int)
        a[k:] = 1
        return {s: a for s in syms}

    off = run_backtest(F, cfg(False), signals=sig)
    on = run_backtest(F, cfg(True), signals=sig)
    e_off = pd.Timestamp(off["trades"].iloc[0]["entry_time"]) if hasattr(off["trades"], "iloc") else pd.Timestamp(off["trades"][0]["entry_time"])
    e_on = pd.Timestamp(on["trades"].iloc[0]["entry_time"]) if hasattr(on["trades"], "iloc") else pd.Timestamp(on["trades"][0]["entry_time"])
    assert e_off == fr["open_time"].iloc[k + 1]
    assert e_on == fr["open_time"].iloc[j + 1] and j > k
    assert on["summary"]["volfb_gate"]["blocked_long_bars"] == int(bl.sum())
