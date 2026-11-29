"""#28 idio_pump_rotation_1h 影子：z 与研究脚本同口径、触发取最大 z、开平仓记账（全部离线，不访问网络）。"""
import math
import os
import random

from qtw import rotation_shadow as S

HR = 3600 * 1000
T0 = 1_795_000_000_000 // HR * HR


def _panel(n=200, jump_coin=None, jump=0.0):
    cl = []
    for j in range(8):
        c, out, rg = 100.0, [], random.Random(11 + j)
        for i in range(n):
            c *= math.exp(rg.gauss(0, 0.005))
            out.append(c)
        cl.append(out)
    if jump_coin is not None:
        cl[jump_coin][-1] *= math.exp(jump)
    return cl


def test_needs_history():
    assert S.trigger(_panel(100)) is None
    assert all(z is None for z in S.zscores(_panel(100)))


def test_pump_triggers_largest():
    assert S.trigger(_panel(200)) is None
    hit = S.trigger(_panel(200, jump_coin=3, jump=0.15))
    assert hit is not None and hit[0] == 3 and hit[1] >= S.K
    assert S.trigger(_panel(200, jump_coin=3, jump=-0.15)) is None   # 只看上行


def test_open_and_exit_accounting():
    b = S.new_book()
    prices = {s: 100.0 for s in S.SYMBOLS}
    rows = S.open_basket(b, "SOLUSDT", prices, T0 + 20_000, T0 - HR, 7.1)
    assert len(rows) == 7 and "SOLUSDT" not in b["positions"]
    p = b["positions"]["BTCUSDT"]
    assert abs(p["notional"] - 125.0) < 1e-9 and p["exit_due_ms"] == T0 + 48 * HR and p["side"] == "long"
    assert S.open_basket(b, "BTCUSDT", prices, T0, T0 - HR, 7.0) == []    # 持仓中不重复开
    assert S.step_exits(b, T0 + 47 * HR, lambda v, s: 110.0) == []
    out = S.step_exits(b, T0 + 48 * HR + 5, lambda v, s: 110.0)
    assert len(out) == 7 and not b["positions"]
    t = b["trades"][-1]
    assert abs(t["pnl_usdt"] - (1.25 * 10 - 1.25 * 110 * S.FEE_TAKER - 125 * S.FEE_TAKER)) < 1e-9


def test_disabled_in_test_mode():
    assert S.enabled() is False
    assert S.start() is False


def test_matches_research_on_official_data():
    base = "/workspace/scratch/deep1h/okx_perp_{}.pkl"
    if not all(os.path.exists(base.format(s)) for s in S.SYMBOLS):
        return
    import numpy as np
    import pandas as pd
    D = {}
    for s in S.SYMBOLS:
        d = pd.read_pickle(base.format(s))
        D[s] = pd.Series(d.close.values, index=pd.to_datetime(d.open_time, utc=True))
    df = pd.DataFrame(D).dropna().tail(1500)
    C = df.to_numpy(float)
    lc = np.log(C)
    r = np.full_like(lc, np.nan)
    r[4:] = lc[4:] - lc[:-4]
    S_ = r.sum(1)
    e = np.column_stack([r[:, j] - (S_ - r[:, j]) / 7 for j in range(8)])
    sd = pd.DataFrame(e).shift(1).rolling(168, min_periods=120).std().to_numpy()
    z = e / sd
    cl = [list(C[:, j]) for j in range(8)]
    for i in (len(C) - 1, len(C) - 300, len(C) - 900):
        zz = S.zscores(cl, i)
        for j in range(8):
            assert abs(zz[j] - z[i, j]) < 1e-6
