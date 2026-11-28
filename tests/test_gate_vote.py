"""三闸门投票（gate_vote_k，默认 0 = 关闭）：k ≥ 1 时 levtok / voldom / volfb 中已开启的闸门同方向 ≥ k 票才拦新开仓。
k = 1 与旧的「任一触发即拦」一致；k 大于已开启闸门数时永不拦；k = 2 时只有两个闸门同时拦才拦；设置校验与环境变量。"""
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


def _levtok_const():
    d = pd.date_range("2024-06-01", "2025-07-01", freq="1D", tz="UTC")
    ms = d.as_unit("ms").asi8
    return ms, np.full(len(d), 2.0), np.full(len(d), 1.0)  # 比值恒定 → x == 均线 → flag 0 → 一直拦新开多


def _cfg(**kw):
    x = S._merge(S.DEFAULTS, {"symbols": ["ETHUSDT"]})
    x["strategy"].update(fast_ma=5, slow_ma=10, trend_ma=0, btc_regime_ma=0, port_vol_target=0, name_vol_target=0,
                         volfb_gate_w=60, volfb_gate_window=200, atr_stop_mult=500.0)
    x["strategy"].update(kw)
    return x


def _run(**kw):
    fr = _frame()
    F = {"spot": {"ETHUSDT": fr.copy()}, "perp": {"ETHUSDT": fr.copy()}}

    def sig(ind, idx, syms):
        a = np.zeros(len(idx), dtype=int)
        for k0 in range(300, len(idx) - 40, 60):
            a[k0:k0 + 30] = 1
        return {s: a for s in syms}

    r = run_backtest(F, _cfg(**kw), signals=sig, levtok_data=_levtok_const())
    return r


def _sig(r):
    tr = r["trades"]
    return [] if len(tr) == 0 else list(zip(tr["entry_time"].astype(str), tr["side"]))


def test_vote_k1_equals_union_and_k_above_enabled_never_blocks():
    union = _run(volfb_gate_enabled=True, levtok_gate_enabled=True)
    k1 = _run(volfb_gate_enabled=True, levtok_gate_enabled=True, gate_vote_k=1)
    assert _sig(union) == _sig(k1)
    assert [x for x in _sig(union) if x[1] == "long"] == []  # levtok 一直拦多
    off = _run()
    k3 = _run(volfb_gate_enabled=True, levtok_gate_enabled=True, gate_vote_k=3)
    assert _sig(off) == _sig(k3) and len(off["trades"]) > 0
    assert k3["summary"]["gate_vote"]["k"] == 3 and k3["summary"]["gate_vote"]["gates"] == ["levtok", "volfb"]


def test_vote_k2_blocks_only_when_both_gates_block():
    only_fb = _run(volfb_gate_enabled=True)
    k2 = _run(volfb_gate_enabled=True, levtok_gate_enabled=True, gate_vote_k=2)
    off = _run()
    assert _sig(only_fb) == _sig(k2)  # levtok 恒拦多 → 2 票等价于 volfb 单独
    assert _sig(only_fb) != _sig(off)


def test_settings_default_validation_env(monkeypatch):
    st = S.validate(S._merge(S.DEFAULTS, {}))["strategy"]
    assert st["gate_vote_k"] == 0 and S.DEFAULTS["strategy"]["gate_vote_k"] == 0
    for v in (-1, 4):
        with pytest.raises(ValueError):
            S.validate(S._merge(S.DEFAULTS, {"strategy": {"gate_vote_k": v}}))
    monkeypatch.setenv("QTW_GATE_VOTE_K", "2")
    assert S.load()["strategy"]["gate_vote_k"] == 2
    monkeypatch.setenv("QTW_GATE_VOTE_K", "9")
    assert S.load()["strategy"]["gate_vote_k"] in (0, 2) and S.load()["strategy"]["gate_vote_k"] != 9
