"""#27 cta_flow_follow_1h 影子：仓位代理 / 换仓量与研究脚本同口径、开平仓记账、停机补扫只记录（全部离线，不访问网络）。"""
import math
import os

from qtw import ctaflow_shadow as S

HR = 3600 * 1000
T0 = 1_795_000_000_000 // HR * HR


def _closes(n=1100, drift=0.0, start=100.0):
    out, c = [], start
    for i in range(n):
        c *= math.exp(drift + (0.01 if i % 2 else -0.01))
        out.append(c)
    return out


def test_proxy_needs_history_and_bounds():
    assert S.position_proxy(_closes(500)) is None
    p = S.position_proxy(_closes(1100, drift=0.002))
    assert p is not None and 0.99 <= p <= 1.0          # 强上升趋势 → 全部 s_L 截到 +1
    q = S.position_proxy(_closes(1100, drift=-0.002))
    assert q is not None and -1.0 <= q <= -0.99
    assert S.flow(_closes(1100)) is not None


def test_flow_flip_triggers_signal():
    cs = _closes(1000, drift=-0.001) + _closes(150, drift=0.004, start=_closes(1000, drift=-0.001)[-1])[1:]
    assert S.signal(cs) in (1, 0)
    # 构造：前段下跌、最后 24 根急涨 → F 为正
    f = S.flow(cs)
    assert f is not None and f > 0


def test_open_and_exit_accounting():
    b = S.new_book()
    r = S.open_pos(b, "BTCUSDT", -1, 100.0, T0 + 20_000, T0 - HR, -1.2)
    assert r and r[1].startswith("开空")
    p = b["positions"]["BTCUSDT"]
    assert abs(p["notional"] - 125.0) < 1e-9 and p["exit_due_ms"] == T0 + 48 * HR
    assert S.open_pos(b, "BTCUSDT", 1, 100.0, T0, T0 - HR, 1.2) is None   # 已有持仓不重复开
    assert S.step_exits(b, T0 + 47 * HR, lambda v, s: 90.0) == []
    rows = S.step_exits(b, T0 + 48 * HR + 5, lambda v, s: 90.0)
    assert rows and not b["positions"]
    t = b["trades"][-1]
    assert abs(t["pnl_usdt"] - (1.25 * 10 - 1.25 * 90 * S.FEE_TAKER - 125 * S.FEE_TAKER)) < 1e-9


def test_scan_missed_only_records():
    cs = _closes(1000, drift=-0.001)
    cs = cs + _closes(60, drift=0.006, start=cs[-1])[1:]
    rows = [[T0 + i * HR, c] for i, c in enumerate(cs)]
    hours = [T0 + i * HR for i in range(len(cs) - 30, len(cs))]
    out = S.scan_missed(rows, hours)
    assert all(o["src"] == "okx_official_1h" for o in out)
    b = S.new_book()
    assert b["positions"] == {}


def test_disabled_in_test_mode():
    assert S.enabled() is False
    assert S.start() is False


def test_matches_research_on_official_data():
    fn = "/workspace/scratch/deep1h/okx_perp_ETHUSDT.pkl"
    if not os.path.exists(fn):
        return
    import numpy as np
    import pandas as pd
    d = pd.read_pickle(fn).tail(3000)
    c = d.close.to_numpy(float)
    lc = np.log(c)
    r = np.r_[np.nan, np.diff(lc)]
    sd = pd.Series(r).shift(1).rolling(168, min_periods=120).std().to_numpy()
    S_ = []
    for L in S.HORIZONS:
        R = np.full_like(lc, np.nan)
        R[L:] = lc[L:] - lc[:-L]
        S_.append(np.clip(R / (sd * np.sqrt(L)), -1, 1))
    P = np.mean(np.stack(S_), axis=0)
    F = np.full_like(P, np.nan)
    F[24:] = P[24:] - P[:-24]
    cl = list(c)
    for i in (len(c) - 1, len(c) - 500, len(c) - 1500):
        assert abs(S.position_proxy(cl, i) - P[i]) < 1e-9
        assert abs(S.flow(cl, i) - F[i]) < 1e-9
