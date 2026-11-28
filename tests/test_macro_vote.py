"""宏观闸门分方向投票（macro_vote_enabled，默认关）：开启后已启用的宏观闸门（lending / custody / cryptoeq / usd / mof / cp / backstop）
同方向拦的票数 ≥ k 才拦新开仓（多 macro_vote_kl、空 macro_vote_ks；0 = 该方向不拦）。k = 1 与旧的「任一触发即拦」一致；
k 大于该方向票源数时永不拦；设置校验与环境变量。"""
import numpy as np
import pandas as pd
import pytest

from qtw import settings as S
from qtw.backtest import run_backtest


def _frame(T=900, start="2025-01-01", seed=0):
    rng = np.random.default_rng(seed)
    t = pd.date_range(start, periods=T, freq="4h", tz="UTC")
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, T)))
    return pd.DataFrame({"open_time": t, "close_time": t + pd.Timedelta(hours=4), "open": c, "high": c * 1.002,
                         "low": c * 0.998, "close": c, "volume": 1.0})


def _rising(freq):
    d = pd.date_range("2024-01-03", "2025-08-01", freq=freq, tz="UTC")
    return d.as_unit("ms").asi8, np.linspace(1.0, 100.0, len(d))  # 单调上升 → cp 利差高于均线、一级信贷高于均线 → 都拦新开多


def _cfg(**kw):
    x = S._merge(S.DEFAULTS, {"symbols": ["ETHUSDT"]})
    x["strategy"].update(fast_ma=5, slow_ma=10, trend_ma=0, btc_regime_ma=0, port_vol_target=0, name_vol_target=0, atr_stop_mult=500.0)
    x["strategy"].update(kw)
    return x


def _run(**kw):
    fr = _frame()
    F = {"spot": {"ETHUSDT": fr.copy()}, "perp": {"ETHUSDT": fr.copy()}}

    def sig(ind, idx, syms):
        a = np.zeros(len(idx), dtype=int)
        for n, k0 in enumerate(range(300, len(idx) - 40, 60)):
            a[k0:k0 + 30] = 1 if n % 2 == 0 else -1
        return {s: a for s in syms}

    return run_backtest(F, _cfg(**kw), signals=sig, cp_data=_rising("1D"), backstop_data=_rising("W-WED"))


def _sig(r):
    tr = r["trades"]
    return [] if len(tr) == 0 else list(zip(tr["entry_time"].astype(str), tr["side"]))


def test_default_off_and_k1_equals_union():
    both = dict(cp_gate_enabled=True, backstop_gate_enabled=True)
    union = _run(**both)
    k1 = _run(**both, macro_vote_enabled=True, macro_vote_kl=1, macro_vote_ks=1)
    assert _sig(union) == _sig(k1)
    assert [x for x in _sig(union) if x[1] == "long"] == []  # 两闸门都一直拦多
    assert [x for x in _sig(union) if x[1] == "short"] != []
    assert union["summary"]["macro_vote"]["enabled"] is False
    assert k1["summary"]["macro_vote"]["gates"] == ["backstop", "cp"]


def test_k2_blocks_only_when_two_gates_agree_and_k0_side_off():
    off = _run()
    k2 = _run(cp_gate_enabled=True, backstop_gate_enabled=True, macro_vote_enabled=True, macro_vote_kl=2, macro_vote_ks=2)
    assert [x for x in _sig(k2) if x[1] == "long"] == [] and len(off["trades"]) > 0
    only_cp = _run(cp_gate_enabled=True, macro_vote_enabled=True, macro_vote_kl=2, macro_vote_ks=2)
    assert _sig(only_cp) == _sig(off)  # 只有 1 票 < 2 → 不拦
    k3 = _run(cp_gate_enabled=True, backstop_gate_enabled=True, macro_vote_enabled=True, macro_vote_kl=3, macro_vote_ks=1)
    assert _sig(k3) == _sig(off)  # 多头 2 票 < 3；空头 0 票
    kl0 = _run(cp_gate_enabled=True, backstop_gate_enabled=True, macro_vote_enabled=True, macro_vote_kl=0, macro_vote_ks=1)
    assert _sig(kl0) == _sig(off)  # 0 = 该方向不拦


def test_settings_default_validation_env(monkeypatch):
    st = S.validate(S._merge(S.DEFAULTS, {}))["strategy"]
    assert st["macro_vote_enabled"] is False and S.DEFAULTS["strategy"]["macro_vote_enabled"] is False
    assert st["macro_vote_kl"] == 2 and st["macro_vote_ks"] == 2
    for v in (-1, 8):
        with pytest.raises(ValueError):
            S.validate(S._merge(S.DEFAULTS, {"strategy": {"macro_vote_kl": v}}))
    monkeypatch.setenv("QTW_MACRO_VOTE", "2,1")
    st = S.load()["strategy"]
    assert st["macro_vote_enabled"] is True and (st["macro_vote_kl"], st["macro_vote_ks"]) == (2, 1)
    monkeypatch.setenv("QTW_MACRO_VOTE", "9,x")
    st = S.load()["strategy"]
    assert not (st["macro_vote_kl"] == 9)
