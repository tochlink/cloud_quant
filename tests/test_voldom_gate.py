"""主流币成交额主导度闸门（可选，默认关）：BTC+ETH 成交额占比 n 根求和 + window 根因果分位与研究同口径、
不看未来、7 币不全失败开放、contra_both（p ≤ 1−q 拦新开多、p ≥ q 拦新开空）、回测接入、设置校验与环境变量。"""
import numpy as np
import pandas as pd
import pytest

from qtw import settings as S
from qtw import voldom_gate as G

BAR = 4 * 3_600_000


def _frames(T=700, start="2025-01-01", seed=0):
    rng = np.random.default_rng(seed)
    t = pd.date_range(start, periods=T, freq="4h", tz="UTC")
    out = {}
    for k, s in enumerate(G.U7):
        vol = np.exp(rng.normal(10 + k * 0.1, 0.5, T))
        close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, T)))
        out[s] = pd.DataFrame({"open_time": t, "close": close, "volume": vol})
    return out


def _st(**kw):
    st = {"voldom_gate_enabled": True, "voldom_gate_series": "majsh", "voldom_gate_n": 30, "voldom_gate_q": 0.8, "voldom_gate_window": 200}
    st.update(kw)
    return st


def test_pct_matches_pandas_research_formula():
    fr = _frames()
    t, S_, p = G.pct_series("okx", fr, "majsh", 30, 200)
    Q = pd.DataFrame({s: fr[s]["volume"] * G.CT["okx"][s] * fr[s]["close"] for s in G.U7})
    sh = ((Q["BTCUSDT"] + Q["ETHUSDT"]).rolling(30).sum() / Q.sum(axis=1).rolling(30).sum()).to_numpy()
    assert np.allclose(S_[29:], sh[29:]) and np.isnan(S_[:29]).all()
    ref = np.full(len(sh), np.nan)
    for i in range(200, len(sh)):
        w = sh[i - 200:i]
        if np.isfinite(w).all() and np.isfinite(sh[i]):
            ref[i] = (w < sh[i]).mean()
    m = np.isfinite(ref)
    assert np.array_equal(m, np.isfinite(p)) and np.allclose(p[m], ref[m])
    tb, _, pb = G.pct_series("okx", fr, "btcsh", 30, 200)
    assert np.isfinite(pb).sum() == m.sum()


def test_no_lookahead_future_bars_do_not_change_past():
    fr = _frames()
    _, _, p1 = G.pct_series("gate", fr, "majsh", 30, 200)
    fr2 = {s: d.copy() for s, d in fr.items()}
    fr2["BTCUSDT"].loc[600:, "volume"] *= 50.0
    _, _, p2 = G.pct_series("gate", fr2, "majsh", 30, 200)
    assert np.allclose(p1[:600], p2[:600], equal_nan=True)
    assert not np.allclose(p1[600:], p2[600:], equal_nan=True)


def test_contra_both_masks_and_disabled():
    fr = _frames()
    t, _, p = G.pct_series("okx", fr, "majsh", 30, 200)
    bl, bs, pv = G.block_mask(_st(), "okx", t, fr)
    m = np.isfinite(p)
    assert np.allclose(pv[m], p[m])
    assert np.array_equal(bl, m & (p <= 0.2 + 1e-12)) and np.array_equal(bs, m & (p >= 0.8 - 1e-12))
    assert bl.any() and bs.any() and not (bl & bs).any()
    z1, z2, zp = G.block_mask(_st(voldom_gate_enabled=False), "okx", t, fr)
    assert not z1.any() and not z2.any() and np.isnan(zp).all()


def test_fail_open_missing_coin_unknown_venue_and_stale():
    fr = _frames()
    t, _, _ = G.pct_series("okx", fr, "majsh", 30, 200)
    fr_miss = {s: d for s, d in fr.items() if s != "AVAXUSDT"}
    for ven, f in (("okx", fr_miss), ("binance", fr)):
        bl, bs, pv = G.block_mask(_st(), ven, t, f)
        assert not bl.any() and not bs.any() and np.isnan(pv).all()
    late = np.array([int(t[-1]) + 3 * BAR], dtype="int64")  # 最新一根早于查询 > 2 根 → 不拦
    bl, bs, pv = G.block_mask(_st(), "okx", late, fr)
    assert np.isnan(pv).all() and not bl.any() and not bs.any()
    st = G.state(_st(), "okx", fr_miss, int(t[-1]))
    assert st["fail_open"].startswith("缺少") and st["block_long"] is False
    st = G.state(_st(), "okx", fr, int(t[-1]))
    assert st["pct"] is not None and st["share"] is not None and st["fail_open"] == ""


def test_datetime_and_int_ms_queries_agree():
    fr = _frames()
    t, _, _ = G.pct_series("okx", fr, "majsh", 30, 200)
    a = G.block_mask(_st(), "okx", t, fr)[2]
    b = G.block_mask(_st(), "okx", pd.to_datetime(t, unit="ms", utc=True), fr)[2]
    assert np.allclose(a, b, equal_nan=True)


def test_settings_defaults_validation_and_env(monkeypatch):
    st = S.validate(S._merge(S.DEFAULTS, {}))["strategy"]
    assert st["voldom_gate_enabled"] is False and S.DEFAULTS["strategy"]["voldom_gate_enabled"] is False
    assert (st["voldom_gate_series"], st["voldom_gate_n"], st["voldom_gate_q"], st["voldom_gate_window"]) == ("majsh", 180, 0.8, 1080)
    for k, v in (("voldom_gate_series", "eth"), ("voldom_gate_n", 1), ("voldom_gate_n", 5000), ("voldom_gate_q", 0.4),
                 ("voldom_gate_q", 1.5), ("voldom_gate_window", 10)):
        with pytest.raises(ValueError):
            S.validate(S._merge(S.DEFAULTS, {"strategy": {k: v}}))
    monkeypatch.setenv("QTW_VOLDOM_GATE", "1")
    assert S.load()["strategy"]["voldom_gate_enabled"] is True
    assert G.need_bars(S.load()["strategy"]) == 180 + 1080 + 10
