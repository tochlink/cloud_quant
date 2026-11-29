"""BTC × 黄金（OKX XAUT-USDT）日收益 90 日相关闸门（可选，默认关）：滚动相关 + 90 日均线与研究同口径、日 + 24h 无前视、
失败开放、cap_short_off（flag=1 只拦新开空、从不拦多）、回测接入、设置校验、OKX K 线解析（只用 confirm=1 已收盘日）。"""
import numpy as np
import pandas as pd
import pytest

from qtw import settings as S
from qtw import btcgold_gate as G

D = 86_400_000
H = 3_600_000


def _days(n=400, start="2025-01-01", seed=3):
    d = pd.date_range(start, periods=n, freq="1D", tz="UTC").as_unit("ms").asi8
    rng = np.random.default_rng(seed)
    z = rng.normal(size=n)
    rb = 0.03 * (0.6 * z + 0.8 * rng.normal(size=n)) * (1 + 0.5 * np.sin(np.arange(n) / 40))
    rx = 0.01 * z
    return d, 50000 * np.exp(np.cumsum(rb)), 2000 * np.exp(np.cumsum(rx))


def test_flag_matches_pandas_research_formula():
    ks, bc, xc = _days()
    grid, rho, ma, f = G.flag_series(ks, bc, xc, 90, 90)
    r = np.log(pd.DataFrame({"b": bc, "x": xc})).diff()
    prho = r.b.rolling(90, min_periods=90).corr(r.x)
    pm = prho.rolling(90, min_periods=90).mean()
    pf = (prho > pm).astype(float)
    pf[pm.isna()] = np.nan
    assert np.array_equal(grid, ks)
    assert np.array_equal(np.isfinite(rho), prho.notna().to_numpy())
    assert np.allclose(rho[np.isfinite(rho)], prho.dropna().to_numpy())
    m = pf.notna().to_numpy()
    assert np.array_equal(m, np.isfinite(f))
    assert np.allclose(ma[m], pm.to_numpy()[m])
    assert np.array_equal(f[m], pf.to_numpy()[m])


def test_missing_day_is_not_filled():
    ks, bc, xc = _days()
    ks2 = np.delete(ks, 250)
    grid, rho, _, _ = G.flag_series(ks2, np.delete(bc, 250), np.delete(xc, 250), 90, 90)
    assert grid.size == ks.size  # 日历展开，不跳日
    assert np.isnan(rho[250:250 + 91]).all()  # 缺日落入的窗口全部 NaN（两根收益依赖缺日）


def test_no_lookahead_known_day_plus_24h():
    ks, bc, xc = _days()
    grid, _, _, f = G.flag_series(ks, bc, xc, 90, 90)
    j = 300
    t_before = int(grid[j]) + 24 * H - 1
    t_at = int(grid[j]) + 24 * H
    a = G.flag_at([t_before, t_at], ks, bc, xc, 90, 90, 3.0)
    assert a[0] == f[j - 1] and a[1] == f[j]


def test_stale_and_disabled_fail_open():
    ks, bc, xc = _days()
    st = {"btcgold_gate_enabled": True}
    late = int(ks[-1]) + 24 * H + 4 * D
    bl, bs, f = G.block_mask(st, [late], ks, bc, xc)
    assert np.isnan(f[0]) and not bs[0] and not bl[0]
    bl, bs, f = G.block_mask({"btcgold_gate_enabled": False}, [int(ks[-1]) + 25 * H], ks, bc, xc)
    assert not bs.any() and not bl.any()


def test_cap_short_off_never_blocks_long():
    ks, bc, xc = _days()
    st = {"btcgold_gate_enabled": True}
    q = ks[200:] + 25 * H
    bl, bs, f = G.block_mask(st, q, ks, bc, xc)
    assert not bl.any()
    ok = np.isfinite(f)
    assert np.array_equal(bs[ok], f[ok] > 0.5)
    assert bs.any() and (~bs[ok]).any()


def test_parse_candles_only_confirmed_closed_days():
    now = 1_700_000_000_000 // D * D + 5 * H
    rows = [[str(now // D * D), "1", "1", "1", "10", "0", "0", "0", "0"],          # 当日未收盘
            [str(now // D * D - D), "1", "1", "1", "11", "0", "0", "0", "1"],
            [str(now // D * D - 2 * D), "1", "1", "1", "12", "0", "0", "0", "0"],  # confirm=0
            [str(now // D * D - 3 * D + 1), "1", "1", "1", "13", "0", "0", "0", "1"]]  # 非整日
    assert G.parse_candles(rows, now_ms=now) == {now // D * D - D: 11.0}


def test_settings_defaults_and_validation(monkeypatch):
    st = S.DEFAULTS["strategy"]
    assert st["btcgold_gate_enabled"] is False and st["btcgold_gate_corr_w"] == 90 and st["btcgold_gate_trend_n"] == 90
    bad = S._merge(S.DEFAULTS, {"strategy": {"btcgold_gate_trend_n": 2}})
    with pytest.raises(ValueError):
        S.validate(bad)


def test_backtest_wires_gate_into_short_block():
    from qtw import backtest as B
    from tests.test_backtest import synth
    data = {"spot": {f"S{i}USDT": synth(1200, seed=20 + i) for i in range(3)},
            "perp": {f"S{i}USDT": synth(1200, seed=20 + i, scale=1.01) for i in range(3)}}
    t0 = pd.Timestamp(data["spot"]["S0USDT"]["open_time"].iloc[0])
    ks, bc, xc = _days(500, start=str((t0 - pd.Timedelta(days=200)).date()))
    c = S.load()
    base = {**c, "symbols": list(data["spot"]), "strategy": {**c["strategy"]}}
    on = {**base, "strategy": {**base["strategy"], "btcgold_gate_enabled": True}}
    r0 = B.run_backtest(data, base, btcgold_data=(ks, bc, xc))
    r1 = B.run_backtest(data, on, btcgold_data=(ks, bc, xc))
    info = next(v["btcgold_gate"] for v in r1.values() if isinstance(v, dict) and "btcgold_gate" in v)
    assert info["enabled"] and info["blocked_short_bars"] > 0
    t0_ = r0["trades"]; t1_ = r1["trades"]
    sides0 = [x.get("side") for x in (t0_.to_dict("records") if hasattr(t0_, "to_dict") else t0_)]
    sides1 = [x.get("side") for x in (t1_.to_dict("records") if hasattr(t1_, "to_dict") else t1_)]
    assert sides1.count("short") <= sides0.count("short")
    off = next(v["btcgold_gate"] for v in r0.values() if isinstance(v, dict) and "btcgold_gate" in v)
    assert off == {"enabled": False}
