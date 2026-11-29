"""#29 weekend_range_fade_1h 影子：周末区间、首次突破、反向开平仓记账、与研究脚本同口径（全部离线，不访问网络）。"""
import math
import os

from qtw import wkndrange_shadow as S

HR = 3600 * 1000
MON = S.MON0 + 200 * S.WK   # 某个周一 00:00 UTC


def _xs(weekend=(0.0, 0.10), path=()):
    """周末 48 根在 [lo, hi] 间来回；周一起按 path 给 x。"""
    lo, hi = weekend
    xs = {MON - 48 * HR + k * HR: (hi if k % 2 else lo) for k in range(48)}
    for k, x in enumerate(path):
        xs[MON + k * HR] = x
    return xs


def test_how_and_range():
    assert S.how(MON) == 0 and S.how(MON + 71 * HR) == 71 and S.how(MON - HR) == 167
    assert S.weekend_range(_xs(), MON + 5 * HR) == (0.10, 0.0)
    xs = _xs()
    for k in range(5):
        xs.pop(MON - 48 * HR + k * HR)
    assert S.weekend_range(xs, MON) is None     # 有效根数 < 44


def test_first_break_only_once():
    xs = _xs(path=[0.05, 0.12, 0.16, 0.2, 0.17])  # 0.5W = 0.05 → 阈值 0.15 / −0.05
    assert S.first_break(xs, MON + HR) == 0
    assert S.first_break(xs, MON + 2 * HR) == 1
    assert S.first_break(xs, MON + 3 * HR) == 0    # 本周已破过
    xs = _xs(path=[0.05, -0.06])
    assert S.first_break(xs, MON + HR) == -1
    xs = _xs(path=[0.05] * 72 + [0.5])
    assert S.first_break(xs, MON + 72 * HR) == 0   # 周四起不看


def test_basket_x():
    assert abs(S.basket_x([math.e, math.e ** 3, None]) - 2.0) < 1e-12
    assert S.basket_x([None, 0]) is None


def test_open_and_exit_accounting():
    b = S.new_book()
    prices = {s: 100.0 for s in S.SYMBOLS}
    rows = S.open_basket(b, 1, prices, MON + 3 * HR + 20_000, MON + 2 * HR)
    assert len(rows) == 8 and all(p["side"] == "short" for p in b["positions"].values())
    p = b["positions"]["BTCUSDT"]
    assert abs(p["notional"] - 125.0) < 1e-9 and p["exit_due_ms"] == MON + 3 * HR + 24 * HR
    assert S.open_basket(b, -1, prices, MON, MON, ) == []    # 持仓中不重复开
    assert S.step_exits(b, MON + 26 * HR, lambda v, s: 90.0) == []
    out = S.step_exits(b, MON + 27 * HR + 5, lambda v, s: 90.0)
    assert len(out) == 8 and not b["positions"]
    t = b["trades"][-1]
    assert abs(t["pnl_usdt"] - (1.25 * 10 - 1.25 * 90 * S.FEE_TAKER - 125 * S.FEE_TAKER)) < 1e-9
    b2 = S.new_book()
    S.open_basket(b2, -1, prices, MON, MON - HR)
    assert all(p["side"] == "long" for p in b2["positions"].values())


def test_disabled_in_test_mode():
    assert S.enabled() is False
    assert S.start() is False


def test_matches_research_on_official_data():
    base = "/workspace/scratch/deep1h/okx_perp_{}.pkl"
    ev = "/workspace/scratch/wkndrange1h/events_real.csv"
    if not (all(os.path.exists(base.format(s)) for s in S.SYMBOLS) and os.path.exists(ev)):
        return
    import pandas as pd
    D = {}
    for s in S.SYMBOLS:
        d = pd.read_pickle(base.format(s))
        D[s] = pd.Series(d.close.values, index=pd.to_datetime(d.open_time, utc=True).astype("datetime64[ms, UTC]").astype("int64"))
    df = pd.DataFrame(D)
    df = df[df.index >= df.index.max() - 60 * 24 * HR]
    xs = {int(t): S.basket_x([None if v != v else float(v) for v in row]) for t, row in zip(df.index, df.to_numpy())}
    mine = sorted(int(t) + HR for t in xs if S.first_break(xs, int(t)) != 0)
    e = pd.read_csv(ev)
    ref = sorted(int(x) for x in e[e.cell == "basket_b0.5_fade_H24"].t_entry_ms if int(x) >= min(xs) + 7 * 24 * HR)
    assert ref and set(ref) <= set(mine)
