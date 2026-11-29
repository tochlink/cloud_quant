"""#25 stinkbid_maker_long_1h 影子：限价公式与研究同口径、穿价成交、持有期满平仓、总敞口（全部离线，不访问网络）。"""
import math
import os

from qtw import stinkbid_shadow as S

HR = 3600 * 1000
T0 = 1_795_000_000_000 // HR * HR


def _closes(n=200, drift=0.0):
    out, c = [], 100.0
    for i in range(n):
        c *= math.exp(drift + (0.01 if i % 2 else -0.01))
        out.append(c)
    return out


def test_limit_price_formula():
    cs = _closes()
    rs = [math.log(cs[i] / cs[i - 1]) for i in range(1, len(cs))][-168:]
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((r - m) ** 2 for r in rs) / (len(rs) - 1))
    assert abs(S.limit_price(cs) - cs[-1] * math.exp(-6 * sd)) < 1e-9
    assert S.limit_price(cs[:100]) is None  # 历史不足 0.9×168


def test_limit_matches_research_sigma_on_official_data():
    fn = "/workspace/scratch/deep1h/okx_perp_BTCUSDT.pkl"
    if not os.path.exists(fn):
        return
    import numpy as np
    import pandas as pd
    d = pd.read_pickle(fn).tail(400)
    c = d.close.to_numpy(float)
    r = np.r_[np.nan, np.diff(np.log(c))]
    sig = pd.Series(r).rolling(168, min_periods=151).std().shift(1).to_numpy()
    lim_research = c[-2] * np.exp(-6 * sig[-1])
    assert abs(S.limit_price(list(c[:-1])) - lim_research) / lim_research < 1e-12


def test_arm_fill_and_exit():
    b = S.new_book()
    cs = _closes()
    S.arm(b, T0, {"BTCUSDT": cs, "ETHUSDT": cs})
    lim = b["arm"]["BTCUSDT"]["lim"]
    assert S.try_fill(b, "BTCUSDT", lim * 0.9995, T0 + 60_000, "t") is None  # 只碰到、未穿 10 bps
    r = S.try_fill(b, "BTCUSDT", lim * 0.995, T0 + 60_000, "t")
    assert r and r[1] == "开多·永续"
    p = b["positions"]["BTCUSDT"]
    assert p["entry"] == lim and abs(p["notional"] - 100.0) < 1e-9 and p["exit_due_ms"] == T0 + 12 * HR
    assert abs(b["fees"] - 100.0 * S.FEE_MAKER) < 1e-12
    assert "BTCUSDT" not in b["arm"]
    # 持仓期间新一小时不再给该币挂单
    S.arm(b, T0 + HR, {"BTCUSDT": cs, "ETHUSDT": cs})
    assert "BTCUSDT" not in b["arm"] and "ETHUSDT" in b["arm"]
    assert S.step_exits(b, T0 + 12 * HR - 1, lambda v, s: lim * 1.02) == []
    rows = S.step_exits(b, T0 + 12 * HR, lambda v, s: lim * 1.02)
    assert rows and not b["positions"]
    t = b["trades"][-1]
    want = 100.0 / lim * (lim * 1.02 - lim) - 100.0 / lim * lim * 1.02 * S.FEE_TAKER - 100.0 * S.FEE_MAKER
    assert abs(t["pnl_usdt"] - want) < 1e-9
    assert abs(S.equity(b) - (1000.0 + want)) < 1e-9


def test_gross_cap():
    b = S.new_book()
    cs = _closes()
    syms = [f"C{i}USDT" for i in range(12)]
    S.arm(b, T0, {s: cs for s in syms})
    n = sum(1 for s in syms if S.try_fill(b, s, b["arm"][s]["lim"] * 0.998, T0 + 1, "t"))
    assert n == 10  # 0.1 × 权益 / 笔，总名义 ≤ 1.0 × 权益
    assert any(x["reason"] == "总敞口已满" for x in b["skips"])


def test_disabled_in_test_mode():
    assert S.enabled() is False
    assert S.start() is False
