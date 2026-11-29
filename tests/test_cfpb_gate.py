"""CFPB 加密诈骗投诉量闸门（可选，默认关）：28 日和 / 90 日均值与研究同口径、日 + 31 天无前视、失败开放、
both（flag=1 拦新开多、flag=0 拦新开空）、回测接入、设置校验、CFPB CSV 解析。"""
import numpy as np
import pandas as pd
import pytest

from qtw import settings as S
from qtw import cfpb_gate as G

D = 86_400_000


def _days(n=400, start="2024-01-01", path=None):
    d = pd.date_range(start, periods=n, freq="D", tz="UTC")
    v = np.round(3 + 2 * np.sin(np.arange(n) / 17.0)) if path is None else path(n)
    return d.as_unit("ms").asi8, np.asarray(v, float)


def test_flag_matches_pandas_research_formula():
    ob, vs = _days(500)
    s, ma, f = G.flag_series(vs, 28, 90)
    ps = pd.Series(vs).rolling(28, min_periods=28).sum()
    pm = ps.rolling(90, min_periods=90).mean()
    m = ~np.isnan(pm.to_numpy())
    assert np.array_equal(m, np.isfinite(f))
    assert np.allclose(s[27:], ps.to_numpy()[27:])
    assert np.allclose(ma[m], pm.to_numpy()[m])
    assert np.array_equal(f[m] > 0.5, (ps > pm).to_numpy()[m])


def test_known_after_31d_no_lookahead():
    ob, vs = _days(300, path=lambda n: np.where(np.arange(n) < 250, 2.0, 40.0))  # 第 250 天起诈骗投诉暴增
    st = {"cfpb_gate_enabled": True}
    known = ob[250] + 31 * D
    bl, bs, f = G.block_mask(st, [known - 1, known], ob, vs)
    assert f[0] == 0.0 and f[1] == 1.0
    assert bs[0] and not bl[0] and bl[1] and not bs[1]


def test_fail_open_when_stale_short_empty_or_disabled():
    ob, vs = _days(300)
    st = {"cfpb_gate_enabled": True, "cfpb_gate_stale_days": 10}
    bl, bs, f = G.block_mask(st, [ob[-1] + 31 * D], ob, vs)
    assert np.isfinite(f[0]) and (bl[0] or bs[0])
    bl, bs, f = G.block_mask(st, [ob[-1] + 45 * D], ob, vs)  # known 之后 14 天 > 10 天 → 过旧
    assert not bl[0] and not bs[0] and np.isnan(f[0])
    bl, bs, f = G.block_mask(st, [ob[100] + 31 * D], ob, vs)  # 历史不足 28 + 90 − 1 天
    assert not bl[0] and not bs[0] and np.isnan(f[0])
    bl, bs, f = G.block_mask(st, [ob[-1]], np.zeros(0, "int64"), np.zeros(0))
    assert not bl[0] and not bs[0]
    bl, bs, f = G.block_mask({}, [ob[-1] + 31 * D], ob, vs)
    assert not bl.any() and not bs.any() and np.isnan(f).all()


def test_state_fail_open_and_reports(monkeypatch):
    monkeypatch.setattr(G, "series", lambda force=False, fetch=True: (np.zeros(0, "int64"), np.zeros(0)))
    out = G.state({"cfpb_gate_enabled": True}, int(pd.Timestamp("2026-11-20", tz="UTC").value // 1_000_000))
    assert out["block_long"] is False and out["block_short"] is False and out["fail_open"]
    ob, vs = _days(300, path=lambda n: 1.0 + np.arange(n) * 0.1)  # 单调上升 → flag 1 → 拦多
    monkeypatch.setattr(G, "series", lambda force=False, fetch=True: (ob, vs))
    out = G.state({"cfpb_gate_enabled": True}, int(ob[-1] + 31 * D))
    assert out["flag"] == 1 and out["block_long"] and not out["block_short"] and out["day"] and out["known_from"]
    assert not G.state({}, int(ob[-1]))["enabled"]


def test_parse_csv_counts_only_virtual_currency():
    txt = ("Date received,Product,Sub-product,Issue,Sub-issue,Company public response,Company,State,ZIP code,Tags,"
           "Submitted via,Date sent to company,Company response to consumer,Timely response?,Complaint ID\n"
           '2026-08-04T18:46:16.000Z,"Money transfer, virtual currency, or money service",Virtual currency,Fraud or scam,None,None,X,TX,1,None,Web,2026-08-04,Closed,Yes,1\n'
           '2026-08-04T19:00:00.000Z,"Money transfer, virtual currency, or money service",Virtual currency,Other transaction problem,None,None,X,TX,1,None,Web,2026-08-04,Closed,Yes,2\n'
           '2026-08-04T19:00:00.000Z,"Money transfer, virtual currency, or money service",Mobile or digital wallet,Fraud or scam,None,None,X,TX,1,None,Web,2026-08-04,Closed,Yes,3\n')
    a, f = G.parse_complaints_csv(txt)
    k = int(pd.Timestamp("2026-08-04", tz="UTC").value // 1_000_000)
    assert a == {k: 2} and f == {k: 1}


def test_settings_defaults_off_and_validation(monkeypatch):
    assert S.DEFAULTS["strategy"]["cfpb_gate_enabled"] is False
    assert S.DEFAULTS["strategy"]["cfpb_gate_trend_n"] == 90 and S.DEFAULTS["strategy"]["cfpb_gate_window"] == 28
    st = dict(S.DEFAULTS["strategy"])
    for k, bad in (("cfpb_gate_window", 3), ("cfpb_gate_trend_n", 5), ("cfpb_gate_stale_days", 100)):
        c = S._merge(S.DEFAULTS, {"strategy": {**st, k: bad}})
        with pytest.raises(ValueError):
            S.validate(c)


def test_backtest_same_function_both_sides():
    from qtw.backtest import run_backtest
    n = 400
    t = pd.date_range("2024-03-01", periods=n, freq="4h", tz="UTC")
    c = 100 + np.sin(np.arange(n) / 7.0)
    df = pd.DataFrame({"open_time": t, "close_time": t + pd.Timedelta(hours=4), "open": c, "high": c + 0.3,
                       "low": c - 0.3, "close": c, "volume": 1.0})
    F = {"spot": {"ETHUSDT": df.copy()}, "perp": {"ETHUSDT": df.copy()}}

    def cfg(on):
        x = S._merge(S.DEFAULTS, {"symbols": ["ETHUSDT"]})
        x["strategy"].update(fast_ma=5, slow_ma=10, trend_ma=0, btc_regime_ma=0, port_vol_target=0, name_vol_target=0,
                             cfpb_gate_enabled=on)
        x["strategy"]["atr_stop_mult"] = 50.0
        return x

    def sig(val):
        def f(ind, idx, syms):
            a = np.zeros(len(idx), dtype=int)
            a[200:] = val
            return {s: a for s in syms}
        return f

    ob, vs = _days(600, start="2023-01-01", path=lambda k: 1.0 + np.arange(k) * 0.1)  # 投诉上升 → flag 1 → 拦多
    bl, bs, _ = G.block_mask(cfg(True)["strategy"], t.as_unit("ms").asi8, ob, vs)
    assert bl[199:].all() and not bs.any()
    off = run_backtest(F, cfg(False), signals=sig(1))
    on = run_backtest(F, cfg(True), signals=sig(1), cfpb_data=(ob, vs))
    assert len(off["trades"]) >= 1 and len(on["trades"]) == 0
    assert on["summary"]["cfpb_gate"]["blocked_long_bars"] == int(bl.sum())
    s_off = run_backtest(F, cfg(False), signals=sig(-1))
    s_on = run_backtest(F, cfg(True), signals=sig(-1), cfpb_data=(ob, vs))
    assert len(s_on["trades"]) == len(s_off["trades"]) >= 1
    ob2, vs2 = _days(600, start="2023-01-01", path=lambda k: 100.0 - np.arange(k) * 0.1)  # 投诉回落 → flag 0 → 拦空
    s_on2 = run_backtest(F, cfg(True), signals=sig(-1), cfpb_data=(ob2, vs2))
    assert len(s_on2["trades"]) == 0
    d_on = run_backtest(F, cfg(False), signals=sig(1), cfpb_data=(ob, vs))
    assert len(d_on["trades"]) == len(off["trades"])
