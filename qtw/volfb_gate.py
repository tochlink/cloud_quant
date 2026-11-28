"""波动反馈（杠杆效应）方向闸门（可选，默认关闭；回测与模拟盘 / 实盘同一函数）。

想法：每个币自己最近 W 根里「前一天收益」与「随后一天绝对收益路径」的相关 rho（杠杆效应 / 波动反馈）。
      rho 处于自身 90 天低位 = 典型杠杆效应（下跌后放波动、上涨后平静 → 上行脆弱）→ 不新开多；
      rho 处于高位 = 反杠杆效应（上涨后放波动 → 空头易被轧）→ 不新开空（align：顺着波动扩张的一侧做）。
      研究（scratch/levfb4h/run.py、output/research_volatility_feedback_gate_4h.csv、docs/volatility_feedback_gate_4h.md）：
      预注册先验 lf_bk_W180_q0.2_align 0/9、回退 lf_coin_W540_q0.2_align 0/9 否决；同一 36 格里的非先验格 lf_coin_W90_q0.2_align 9/9，
      2026-03 后边际很薄、逐月 4/4、5/3（< 6/9），W 邻域塌 → 弱观察，只做纸面前向检验（8804 paper-volfb）。
数据：本所官方 USDT 永续 4h K 线收盘价（引擎 / 回测本来就在用的同一份 K 线），只用真实值。

公式（与研究脚本同口径）：
  r_s = ln C_s − ln C_{s−1}
  x_s = Σ_{k=6..11} r_{s−k}（前一天），y_s = Σ_{k=0..5} |r_{s−k}|（随后一天路径）
  rho_t = Pearson corr(x_s, y_s)，s ∈ (t−W, t]（W = 90 根，含当根，收盘时已知，与 #1 信号同一时刻）
  p_t = 前 window 根（540 = 90 天）rho 中严格小于 rho_t 的比例（因果分位）
  闸门（align）：p ≤ q 拦新开多；p ≥ 1 − q 拦新开空（q = 0.2）。已持同向仓位不动，只拦新开仓 / 反手。
失败开放：历史不足 / 最新一根早于查询时刻超过 2 根 → NaN → 不拦。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BAR_MS = 4 * 3_600_000
H = 6  # 一天 = 6 根 4h


def gate_cfg(st: dict) -> dict:
    return {"enabled": bool(st.get("volfb_gate_enabled", False)),
            "w": int(st.get("volfb_gate_w", 90) or 90),
            "q": float(st.get("volfb_gate_q", 0.2) or 0.2),
            "window": int(st.get("volfb_gate_window", 540) or 540)}


def need_bars(st: dict) -> int:
    g = gate_cfg(st)
    return g["w"] + g["window"] + 2 * H + 10


def _ms(x) -> np.ndarray:
    a = np.asarray(x)
    if np.issubdtype(a.dtype, np.integer):
        return a.astype("int64")
    if np.issubdtype(a.dtype, np.datetime64):
        return a.astype("datetime64[ms]").astype("int64")
    return pd.DatetimeIndex(pd.to_datetime(x, utc=True)).as_unit("ms").asi8


def rho_series(close, w: int) -> np.ndarray:
    r = np.log(pd.Series(np.asarray(close, float))).diff()
    x = r.rolling(H, min_periods=H).sum().shift(H)
    y = r.abs().rolling(H, min_periods=H).sum()
    return x.rolling(w, min_periods=w).corr(y).to_numpy()


def pct_of(v: np.ndarray, window: int) -> np.ndarray:
    v = np.asarray(v, float)
    p = np.full(len(v), np.nan)
    if len(v) > window:
        from numpy.lib.stride_tricks import sliding_window_view as swv
        Wd = swv(v[:-1], window)
        cur = v[window:]
        ok = np.isfinite(Wd).all(axis=1) & np.isfinite(cur)
        p[window:] = np.where(ok, (Wd < cur[:, None]).mean(axis=1), np.nan)
    return p


def pct_series(frame, w: int = 90, window: int = 540):
    """frame: DataFrame(open_time, close)（一个币的官方永续 4h K 线）。返回 (open_ms, rho, p)。"""
    if frame is None or not len(frame):
        e = np.zeros(0)
        return np.zeros(0, "int64"), e, e.copy()
    t = _ms(frame["open_time"])
    o = np.argsort(t, kind="stable")
    t = t[o]
    c = np.asarray(frame["close"], float)[o]
    keep = np.r_[True, np.diff(t) > 0]
    t, c = t[keep], c[keep]
    rho = rho_series(c, w)
    return t, rho, pct_of(rho, window)


def block_mask(st: dict, open_ms, frame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """回测 / 引擎共用（单币）：对一组信号 K 线开盘时间返回 (拦新开多, 拦新开空, p)。p 取 open_time ≤ t 的最近一根（≤ 2 根以内），NaN 不拦。"""
    g = gate_cfg(st)
    q = np.asarray(_ms(open_ms), dtype="int64").reshape(-1)
    z = np.zeros(q.shape, dtype=bool)
    out = np.full(q.shape, np.nan)
    if not g["enabled"]:
        return z, z.copy(), out
    t, _, p = pct_series(frame, g["w"], g["window"])
    if t.size:
        j = np.searchsorted(t, q, side="right") - 1
        jj = np.clip(j, 0, None)
        ok = (j >= 0) & ((q - t[jj]) <= 2 * BAR_MS)
        out[ok] = p[jj[ok]]
    f = np.isfinite(out)
    return f & (out <= g["q"] + 1e-12), f & (out >= 1 - g["q"] - 1e-12), out


def state(st: dict, frame, signal_open_ms: int | None) -> dict:
    """引擎用（单币）：最近已收盘信号 K 线上的闸门状态（含失败开放原因）。"""
    g = gate_cfg(st)
    out = {"enabled": g["enabled"], "w": g["w"], "q": g["q"], "window": g["window"],
           "rho": None, "pct": None, "block_long": False, "block_short": False, "fail_open": ""}
    if not g["enabled"]:
        return out
    if frame is None or not len(frame):
        out["fail_open"] = "缺少永续 K 线"
        return out
    if signal_open_ms is None:
        out["fail_open"] = "无信号 K 线"
        return out
    t, rho, _ = pct_series(frame, g["w"], g["window"])
    bl, bs, pv = block_mask(st, [int(signal_open_ms)], frame)
    j = int(np.searchsorted(t, int(signal_open_ms), side="right") - 1) if t.size else -1
    if j >= 0 and np.isfinite(rho[j]):
        out["rho"] = round(float(rho[j]), 4)
    out["pct"] = None if not np.isfinite(pv[0]) else round(float(pv[0]), 4)
    out["block_long"], out["block_short"] = bool(bl[0]), bool(bs[0])
    if out["pct"] is None:
        out["fail_open"] = f"历史不足（需 ≥ {need_bars(st)} 根 4h K 线，当前 {int(t.size)}）或数据过旧"
    return out
