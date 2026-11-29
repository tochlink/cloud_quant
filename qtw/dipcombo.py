"""#26 dipbuy_combo（只读视图，纸面）：#14 capitulation_dvol_1h 影子 × wA + #25 stinkbid_maker_long_1h 影子 合成的「急跌接盘」组合子账本。

* 研究：docs/dipbuy_combo_capdvol_stinkbid_1h.md（预注册先验 sum_wA0.5：#14 按 0.5 倍权益名义 + #25 每笔 0.1 倍权益，全部成交都记）。
* 纯只读：不开新线程、不下任何单（真实 / 交易所模拟都不下）、不碰默认 1000U 账本和实盘闸门；
  只读取两本已有影子账本（shadow_books 表里的 #14、#25 运行时状态）按权重合成权益曲线，供前向纸面检验对照回测。
* 默认关：环境变量 QTW_SHADOW_DIPCOMBO=1 才在 /api/shadow/dipcombo 返回合成值；否则只返回 enabled=false 与参数。
* 合成：eq = 1000 + wA × (eq_14 − 1000_14) / 1000_14 × 1000 + (eq_25 − 1000_25) / 1000_25 × 1000（两本各按自身起始权益归一）。
"""
from __future__ import annotations

import os

SID = "dipbuy_combo_1h"
NO = 26
NAME = "急跌接盘组合（#14 投降∪DVOL ×0.5 + #25 深挂接针，短线 1h，只读影子视图）"
START_EQ = 1000.0
SID_A = "capitulation_dvol_1h"
SID_B = "stinkbid_maker_long_1h"


def enabled() -> bool:
    return os.environ.get("QTW_SHADOW_DIPCOMBO", "0") == "1"


def weight_a() -> float:
    try:
        w = float(os.environ.get("QTW_DIPCOMBO_WA", "0.5"))
    except ValueError:
        w = 0.5
    return min(max(w, 0.0), 2.0)


def combine(eq_a: float | None, start_a: float | None, eq_b: float | None, start_b: float | None, w_a: float = 0.5) -> dict:
    """两本影子权益 → 合成权益（缺一本时该腿按 0 收益，绝不编造）。"""
    ra = (float(eq_a) / float(start_a) - 1.0) if eq_a is not None and start_a else 0.0
    rb = (float(eq_b) / float(start_b) - 1.0) if eq_b is not None and start_b else 0.0
    eq = START_EQ * (1.0 + w_a * ra + rb)
    return {"equity": round(eq, 4), "ret_a": ra, "ret_b": rb, "w_a": w_a,
            "contrib_a_usdt": round(START_EQ * w_a * ra, 4), "contrib_b_usdt": round(START_EQ * rb, 4)}


def status() -> dict:
    base = {"sid": SID, "no": NO, "name": NAME, "enabled": enabled(), "read_only": True,
            "params": {"w_a": weight_a(), "leg_a": SID_A, "leg_b": SID_B, "b_per_fill": 0.1}}
    if not enabled():
        return base
    eq_a = st_a = eq_b = st_b = None
    n_a = n_b = 0
    try:
        from . import shadow as SH
        b = SH.book(SID_A)
        eq_a, st_a, n_a = SH.equity(b), b.get("start_equity", START_EQ), len(b.get("trades", []))
    except Exception as e:  # 账本读不到：该腿按 0，记录原因
        base["error_a"] = str(e)
    try:
        from . import stinkbid_shadow as SB
        s = SB.status()
        if "equity" in s:
            eq_b, st_b, n_b = s["equity"], s.get("start_equity", START_EQ), int(s.get("closed", 0))
    except Exception as e:
        base["error_b"] = str(e)
    return {**base, **combine(eq_a, st_a, eq_b, st_b, weight_a()), "start_equity": START_EQ,
            "leg_a_equity": eq_a, "leg_b_equity": eq_b, "leg_a_trades": n_a, "leg_b_closed": n_b}
