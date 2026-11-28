"""P&L 自适应仓位乘子（#18 / #19）：公式、预热、热加载、未缩放状态、与 #13 的逐笔一致（乘子 1 时）。"""
import numpy as np
import pandas as pd
import pytest

from qtw import db, shadow, paths
from qtw import pnl_adapt as PA
from qtw import settings as S
from tests.test_shadow_hold_expiry import _data, _at

P = {"N": 3, "k": 0.5, "s": 0.02, "lo": 0.25, "hi": 1.5, "sgn": 1}


@pytest.fixture(autouse=True)
def _noconf():
    c = paths.DATA_DIR / PA.CONF_NAME
    paths.ensure_dirs()
    if c.exists():
        c.unlink()
    PA._CACHE.update(mtime=None, vals={})
    yield
    if c.exists():
        c.unlink()
    PA._CACHE.update(mtime=None, vals={})


def test_warmup_is_one():
    m, i = PA.multiplier([0.05] * 5, PA.params(P))
    assert m == 1.0 and i["why"] == "warmup"


def test_formula_follow_and_contra_and_clip():
    h = [0.01, 0.01, 0.01, 0.01, -0.03, -0.03, 0.04]  # N=3: E = mean(-0.03,-0.03,0.04)=-0.0067; mu = mean(all)
    mu = sum(h) / len(h)
    e = sum(h[-3:]) / 3
    m, _ = PA.multiplier(h, PA.params(P))
    assert m == pytest.approx(1 + 0.5 * (e - mu) / 0.02)
    mc, _ = PA.multiplier(h, PA.params({**P, "sgn": -1}))
    assert mc == pytest.approx(1 - 0.5 * (e - mu) / 0.02)
    big, _ = PA.multiplier([0.0] * 6 + [1.0, 1.0, 1.0], PA.params(P))
    assert big == 1.5
    small, _ = PA.multiplier([0.0] * 6 + [-1.0, -1.0, -1.0], PA.params(P))
    assert small == 0.25
    off, i = PA.multiplier(h, PA.params({**P, "sgn": 0}))
    assert off == 1.0 and i["why"] == "off"


def test_conf_hot_reload_and_bad_lines():
    c = paths.DATA_DIR / PA.CONF_NAME
    assert PA.params(P)["k"] == 0.5
    c.write_text("# x\nk=1.0\nhi=1.2\nbad line\nN=abc\nenabled=1\n", encoding="utf-8")
    p = PA.params(P)
    assert p["k"] == 1.0 and p["hi"] == 1.2 and p["N"] == 3
    c.write_text("enabled=0\n", encoding="utf-8")
    import os
    os.utime(c, ns=(1, 1 + 10**9))
    m, i = PA.multiplier([0.0] * 6 + [1.0] * 3, PA.params(P))
    assert m == 1.0 and i["why"] == "off"
    c.unlink()
    assert PA.params(P)["k"] == 0.5


def test_record_close_unscaled_return():
    b = {"positions": {}}
    PA.record_close(b, {"signal_bar": "t1", "pnl_usdt": 3.0, "notional": 50.0, "pnl_mult": 0.5})
    assert b["adapt_hist"] == [pytest.approx(0.06)]  # 3/50：pnl 与名义同乘子，比值即未缩放收益
    b["positions"]["X"] = {"signal_bar": "t2"}
    PA.record_close(b, {"signal_bar": "t2", "pnl_usdt": 1.0, "notional": 50.0})
    assert len(b["adapt_hist"]) == 1  # 事件仍有未平仓位：不结算


@pytest.fixture()
def fresh(monkeypatch):
    monkeypatch.setattr(shadow, "_px", lambda venue, sym, market, fb: (float(fb), "bar_close"))
    for sid in ("capitulation_1h", "capitulation_1h_pnl"):
        shadow._BOOKS.pop(sid, None)
        shadow._ensure()
        db.execute("DELETE FROM shadow_books WHERE sid=?", (sid,))
    yield
    for sid in ("capitulation_1h", "capitulation_1h_pnl"):
        shadow._BOOKS.pop(sid, None)


def test_identical_to_13_in_warmup_and_scales_after(fresh):
    cfg = S.load()
    shadow.decide("capitulation_1h", _data(120, [119]), cfg, _at(119))
    shadow.decide("capitulation_1h_pnl", _data(120, [119]), cfg, _at(119))
    a, b = shadow.book("capitulation_1h"), shadow.book("capitulation_1h_pnl")
    assert {s: p["notional"] for s, p in a["positions"].items()} == {s: p["notional"] for s, p in b["positions"].items()}
    assert all(p["pnl_mult"] == 1.0 for p in b["positions"].values())
    # 注入 6 笔历史，近 3 笔很好 → 乘子 > 1，名义按乘子放大
    b["positions"].clear(); b["last_trigger"] = {}
    b["adapt_hist"] = [0.0] * 6 + [0.05] * 3
    shadow.decide("capitulation_1h_pnl", _data(120, [119]), cfg, _at(119))
    mult = PA.multiplier(b["adapt_hist"], PA.params(R_P()))[0]
    assert mult > 1.0
    pa = shadow.book("capitulation_1h_pnl")["positions"]["BTCUSDT"]
    assert pa["pnl_mult"] == pytest.approx(mult)
    assert pa["notional"] == pytest.approx(a["positions"]["BTCUSDT"]["notional"] * mult, rel=1e-3)  # 权益因前一次入场费略有差异
    assert "last_pnl_adapt" in shadow.book("capitulation_1h_pnl")


def R_P():
    from qtw import strategies as R
    return R.BY_ID["capitulation_1h_pnl"]["pnl_adapt"]


def test_non_adapt_books_untouched():
    from qtw import strategies as R
    assert all("pnl_adapt" not in R.BY_ID[s] for s in ("capitulation_1h", "capitulation_dvol_1h", "ma_trend"))
