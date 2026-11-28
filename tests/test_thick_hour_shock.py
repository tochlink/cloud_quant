import numpy as np
import pandas as pd

from qtw import settings as S
from qtw import strategies as R


def _ind(n, shock_at=None, shock=0.0, hot_hour=14, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.002, n)
    if shock_at is not None:
        r[shock_at] = shock
    c = 100 * np.exp(np.cumsum(r))
    hours = np.arange(n) % 168
    v = np.where(hours % 24 == hot_hour, 3000.0, 1000.0) * (1 + 0.05 * rng.random(n))
    d = pd.DataFrame({"close": c, "high": c, "low": c, "open": c, "volume": v})
    return {"spot": {"S0": d}, "perp": {"S0": d}}


P = R.BY_ID["thick_hour_shock_fade_1h"]["params"]


def test_hot_hour_up_shock_fades_short_for_hold_bars():
    n = 168 * 13 + 60
    i = 168 * 13 + 14  # 周内小时 14 = 热时段
    sig = R.sig_thick_hour_shock_fade(_ind(n, i, 0.05), None, ["S0"], P)["S0"]
    assert sig[i] == -1 and (sig[i:i + P["hold"]] == -1).all()
    assert sig[i + P["hold"]] == 0 and sig[:i].sum() == 0


def test_cold_hour_shock_ignored_and_down_shock_goes_long():
    n = 168 * 13 + 60
    cold = 168 * 13 + 3
    assert R.sig_thick_hour_shock_fade(_ind(n, cold, 0.05), None, ["S0"], P)["S0"].sum() == 0
    hot = 168 * 13 + 14
    sig = R.sig_thick_hour_shock_fade(_ind(n, hot, -0.05), None, ["S0"], P)["S0"]
    assert sig[hot] == 1


def test_short_history_no_signal_and_cfg():
    sig = R.sig_thick_hour_shock_fade(_ind(500, 400, 0.08), None, ["S0"], P)["S0"]
    assert sig.sum() == 0
    spec = R.BY_ID["thick_hour_shock_fade_1h"]
    assert spec["no"] == 24 and spec["interval"] == "1h" and spec["bars"] >= 168 * P["weeks"] + 200
    assert R.is_event("thick_hour_shock_fade_1h")
    c = R.strategy_cfg(S.DEFAULTS, "thick_hour_shock_fade_1h")
    assert c["risk"]["max_weight_per_name"] == 0.125 and c["strategy"]["atr_stop_mult"] == 50.0
    assert S.DEFAULTS["risk"]["max_weight_per_name"] == 0.2
    assert R.VERDICTS["thick_hour_shock_fade_1h"]["status"] == "观察"
