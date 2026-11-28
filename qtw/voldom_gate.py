"""主流币成交额主导度闸门（可选，默认关闭；回测与模拟盘 / 实盘同一函数）。

想法：固定 7 币池（BTC ETH SOL XRP DOGE ADA AVAX，默认 8 币去 BNB）里 BTC+ETH 永续成交额的占比 = 资金在主流币 vs 山寨币之间的轮动。
      占比处于自身 180 天低位（山寨投机过热）时不新开多；处于高位（资金挤回主流币 = 去杠杆 / 投降）时不新开空（contra_both）。
      研究里预注册的先验（BTC 占比高 = 避险 → 拦多 / 低 = 风险偏好 → 拦空，btcsh_n42_both_q0.8）2/9 否决；
      本闸门是同一 48 格预注册网格里的镜像格 majsh_n180_contra_both_q0.8（7/9），只做纸面前向检验（8803 paper-voldom）。
数据（只用官方真实值，绝不补造）：本所官方 USDT 永续 4h K 线（引擎 / 回测本来就在用的同一份 K 线）的成交量（张）
      × 官方合约面值（OKX public/instruments ctVal、Gate futures/usdt/contracts quanto_multiplier）× 收盘价 = USDT 成交额。

公式（与研究脚本 scratch/btcvoldom4h/run.py 同口径，docs/btc_volume_dominance_gate_4h.md）：
  QV_s,t = 张数 × 面值 × 收盘；7 币按 open_time 取交集（任一币缺该根 → 该根不参与）
  S_t    = Σ_{近 n 根} (QV_BTC + QV_ETH) / Σ_{近 n 根} Σ_7 QV（n = 180 根 = 30 天，含当根，当根收盘时已知，与 #1 信号同一时刻）
  p_t    = 前 window 根（1080 = 180 天）S 中严格小于 S_t 的比例（因果分位）
  闸门（contra_both）：p ≤ 1 − q 拦新开多；p ≥ q 拦新开空（q = 0.8）。已持同向仓位不动，只拦新开仓 / 反手。
失败开放：7 币不全 / 历史不足 / 最新一根早于查询时刻超过 2 根 → NaN → 不拦。
"""
from __future__ import annotations

import numpy as np

U7 = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT")
# 官方合约面值（2026-11-28 从 OKX public/instruments、Gate futures/usdt/contracts 读取）
CT = {"okx": {"BTCUSDT": 0.01, "ETHUSDT": 0.1, "SOLUSDT": 1.0, "XRPUSDT": 100.0, "DOGEUSDT": 1000.0, "ADAUSDT": 100.0, "AVAXUSDT": 1.0},
      "gate": {"BTCUSDT": 0.0001, "ETHUSDT": 0.01, "SOLUSDT": 1.0, "XRPUSDT": 10.0, "DOGEUSDT": 10.0, "ADAUSDT": 10.0, "AVAXUSDT": 1.0}}
BAR_MS = 4 * 3_600_000


def gate_cfg(st: dict) -> dict:
    return {"enabled": bool(st.get("voldom_gate_enabled", False)),
            "series": str(st.get("voldom_gate_series", "majsh") or "majsh"),
            "n": int(st.get("voldom_gate_n", 180) or 180),
            "q": float(st.get("voldom_gate_q", 0.8) or 0.8),
            "window": int(st.get("voldom_gate_window", 1080) or 1080)}


def need_bars(st: dict) -> int:
    g = gate_cfg(st)
    return g["n"] + g["window"] + 10


def _ms(x) -> np.ndarray:
    a = np.asarray(x)
    if np.issubdtype(a.dtype, np.integer):
        return a.astype("int64")  # 已是 UTC 毫秒
    if np.issubdtype(a.dtype, np.datetime64):
        return a.astype("datetime64[ms]").astype("int64")
    try:
        import pandas as pd
        return pd.DatetimeIndex(pd.to_datetime(x, utc=True)).as_unit("ms").asi8
    except Exception:  # noqa: BLE001
        return a.astype("int64")


def pct_series(venue: str, perp_frames: dict, series: str = "majsh", n: int = 180, window: int = 1080):
    """perp_frames: {symbol: DataFrame(open_time, close, volume)}（官方永续 4h K 线，volume = 张）。
    返回 (open_ms, S, p)；7 币不全或未知交易所 → 空数组。"""
    ct = CT.get(str(venue).lower())
    if ct is None or any(s not in (perp_frames or {}) or perp_frames[s] is None or not len(perp_frames[s]) for s in U7):
        e = np.zeros(0)
        return np.zeros(0, "int64"), e, e.copy()
    qv = {}
    for s in U7:
        df = perp_frames[s]
        t = _ms(df["open_time"])
        v = np.asarray(df["volume"], float) * ct[s] * np.asarray(df["close"], float)
        qv[s] = dict(zip(t.tolist(), v.tolist()))
    common = sorted(set.intersection(*(set(d) for d in qv.values())))
    t = np.asarray(common, dtype="int64")
    M = np.array([[qv[s][k] for k in common] for s in U7], dtype=float)  # 7 × T
    num = M[0] + M[1] if series == "majsh" else M[0]
    den = M.sum(axis=0)
    S = np.full(t.shape, np.nan)
    if t.size >= n:
        cn = np.cumsum(np.r_[0.0, num]); cd = np.cumsum(np.r_[0.0, den])
        sn = cn[n:] - cn[:-n]; sd = cd[n:] - cd[:-n]
        S[n - 1:] = np.where(sd > 0, sn / np.where(sd > 0, sd, 1.0), np.nan)
    p = np.full(t.shape, np.nan)
    if t.size > window:
        from numpy.lib.stride_tricks import sliding_window_view as swv
        W = swv(S[:-1], window)
        cur = S[window:]
        ok = np.isfinite(W).all(axis=1) & np.isfinite(cur)
        p[window:] = np.where(ok, (W < cur[:, None]).mean(axis=1), np.nan)
    return t, S, p


def block_mask(st: dict, venue: str, open_ms, perp_frames: dict | None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """回测 / 引擎共用：对一组信号 K 线开盘时间 t 返回 (拦新开多, 拦新开空, p)。p 取 open_time ≤ t 的最近一根（≤ 2 根以内），NaN 不拦。"""
    g = gate_cfg(st)
    q = np.asarray(_ms(open_ms), dtype="int64").reshape(-1)
    z = np.zeros(q.shape, dtype=bool)
    out = np.full(q.shape, np.nan)
    if not g["enabled"]:
        return z, z.copy(), out
    t, _, p = pct_series(venue, perp_frames or {}, g["series"], g["n"], g["window"])
    if t.size:
        j = np.searchsorted(t, q, side="right") - 1
        jj = np.clip(j, 0, None)
        ok = (j >= 0) & ((q - t[jj]) <= 2 * BAR_MS)
        out[ok] = p[jj[ok]]
    f = np.isfinite(out)
    return f & (out <= 1 - g["q"] + 1e-12), f & (out >= g["q"] - 1e-12), out


def state(st: dict, venue: str, perp_frames: dict | None, signal_open_ms: int | None) -> dict:
    """引擎用：最近已收盘信号 K 线开盘时间上的闸门状态（含失败开放原因）。"""
    g = gate_cfg(st)
    out = {"enabled": g["enabled"], "series": g["series"], "n": g["n"], "q": g["q"], "window": g["window"],
           "share": None, "pct": None, "block_long": False, "block_short": False, "eval_open_ms": signal_open_ms, "fail_open": ""}
    if not g["enabled"]:
        return out
    missing = [s for s in U7 if s not in (perp_frames or {}) or perp_frames[s] is None or not len(perp_frames[s])]
    if missing:
        out["fail_open"] = "缺少永续 K 线：" + ",".join(missing)
        return out
    if signal_open_ms is None:
        out["fail_open"] = "无信号 K 线"
        return out
    t, S, p = pct_series(venue, perp_frames, g["series"], g["n"], g["window"])
    bl, bs, pv = block_mask(st, venue, [int(signal_open_ms)], perp_frames)
    if t.size:
        j = int(np.searchsorted(t, int(signal_open_ms), side="right") - 1)
        if j >= 0 and np.isfinite(S[j]):
            out["share"] = round(float(S[j]), 4)
    out["pct"] = None if not np.isfinite(pv[0]) else round(float(pv[0]), 4)
    out["block_long"], out["block_short"] = bool(bl[0]), bool(bs[0])
    if out["pct"] is None:
        out["fail_open"] = f"历史不足（需 ≥ {need_bars(st)} 根对齐 4h K 线，当前 {int(t.size)}）或数据过旧"
    return out
