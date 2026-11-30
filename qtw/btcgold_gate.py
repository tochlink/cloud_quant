"""BTC × 黄金日收益滚动相关体制闸门（可选，默认关闭；回测与模拟盘 / 实盘同一函数）。

想法：BTC 与黄金（OKX 官方 XAUT-USDT）日收益的 90 日滚动相关 rho 高于自身 90 日均线 = 「数字黄金 / 货币贬值对冲」
      叙事正在加强 → 不新开空（cap_short_off：只拦新开空，不拦多）。
      注意：研究里预注册的先验 rho60_trend_n180_cap_short_off 被否决（1/9，post 崩），本闸门是 75 格里非先验的
      rho90_trend_n90_cap_short_off（7/9，post 两所 +78% vs +60%，逐月 6/3；邻域 n45–150 稳定，8 个平移安慰剂 post 全更差；
      但 W=60 同形式邻域崩、深未见边际很薄）→ 弱观察，只做纸面前向检验（paper-btcgold）。
数据（只用官方真实值，绝不补造）：OKX 官方 v5 /market/candles?instId=XAUT-USDT|BTC-USDT&bar=1Dutc（UTC 日 K，只用 confirm=1 已收盘日）。
缓存：DATA_DIR/okx_btc_xaut_daily.csv（data/ 不入库）；每 1 小时刷新一次（运行中自动，无需重启），失败时用已有缓存并记日志。

公式（与研究脚本 scratch/btcgoldcorr4h/run.py 同口径，docs/btc_gold_corr_regime_gate_4h.md）：
  r_d     = ln(C_d / C_{d−1})（BTC、XAUT 各自；任一日缺失 → 该日及依赖窗口 NaN，按连续 UTC 日历，不跳日）
  rho_d   = 最近 W=90 日（含当日）r_btc 与 r_xaut 的 Pearson 相关，窗口内有 NaN → NaN
  M_d     = rho 最近 n=90 日均值（窗口内有 NaN → NaN）
  flag_d  = 1 若 rho_d > M_d，否则 0
  可用时刻 known_d = 日 D + 24 小时（D 日 K 收盘）。信号 K 线开盘时间 t 上取 known ≤ t 的最新一日 flag；
  flag = 1 时不新开空（已持同向仓位不动，只拦新开仓 / 反手）。
失败开放：取不到数据 / 最新已知日早于 t − stale_days / 历史不足 → NaN → 不拦，并记录原因。
"""
from __future__ import annotations

import csv
import json
import logging
import threading
import time
import urllib.request

import numpy as np

from .paths import DATA_DIR

log = logging.getLogger(__name__)
URL = "https://www.okx.com/api/v5/market/candles?instId={inst}&bar=1Dutc&limit={limit}"
INSTS = ("BTC-USDT", "XAUT-USDT")
D_MS = 86_400_000
LAG_MS = 24 * 3_600_000
REFRESH_SEC = 3600.0
RETRY_SEC = 600.0
_LOCK = globals().get("_LOCK") or threading.Lock()  # 热加载重载本模块时沿用同一把锁
_MEM: dict = {}


def _path():
    return DATA_DIR / "okx_btc_xaut_daily.csv"


def parse_candles(rows, now_ms: int | None = None) -> dict[int, float]:
    """OKX v5 candles 行 → {UTC 日 00:00 毫秒: 收盘价}；只保留 confirm=1 且已收盘的完整日。"""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    out: dict[int, float] = {}
    for r in rows or []:
        try:
            t = int(r[0])
            c = float(r[4])
            conf = str(r[8]) if len(r) > 8 else "1"
        except (TypeError, ValueError, IndexError):
            continue
        if conf != "1" or t % D_MS or t + D_MS > now_ms or not c > 0:
            continue
        out[t] = c
    return out


def _download(limit: int = 300) -> dict[str, dict[int, float]]:
    out = {}
    for inst in INSTS:
        req = urllib.request.Request(URL.format(inst=inst, limit=int(limit)), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = parse_candles((json.loads(r.read().decode("utf-8", "replace")) or {}).get("data"))
        if not d:
            raise RuntimeError(f"OKX {inst} 日 K 返回空数据")
        out[inst] = d
    return out


def _read_cache() -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = {i: {} for i in INSTS}
    p_ = _path()
    if not p_.exists():
        return out
    with open(p_, newline="") as f:
        for row in csv.DictReader(f):
            try:
                t = int(row["day_ms"])
                out["BTC-USDT"][t] = float(row["btc_close"])
                out["XAUT-USDT"][t] = float(row["xaut_close"])
            except (KeyError, ValueError):
                continue
    return out


def _write_cache(d: dict[str, dict[int, float]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = _path().with_suffix(".tmp")
    ks = sorted(set(d["BTC-USDT"]) & set(d["XAUT-USDT"]))
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day_ms", "day", "btc_close", "xaut_close"])
        w.writerows((k, str(np.datetime64(k, "ms").astype("datetime64[D]")), d["BTC-USDT"][k], d["XAUT-USDT"][k]) for k in ks)
    tmp.replace(_path())


def series(force: bool = False, fetch: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 (UTC 日 00:00 毫秒 升序, BTC 收盘, XAUT 收盘)，只含两边都有值的日。按需刷新；失败时返回已有真实数据。"""
    with _LOCK:
        m = _MEM.setdefault("bg", {"t": 0.0, "rows": None, "err": ""})
        d = m["rows"]
        if d is None:
            d = _read_cache()
            m["rows"] = d
        age = time.time() - float(m["t"] or 0)
        have = set(d["BTC-USDT"]) & set(d["XAUT-USDT"])
        stale = (not have) or max(have) < int(time.time() * 1000) - 2 * D_MS
        if fetch and (force or age >= REFRESH_SEC or (stale and age >= RETRY_SEC)):
            m["t"] = time.time()
            try:
                new = _download()
                changed = False
                for i in INSTS:
                    for k, v in new[i].items():
                        if d[i].get(k) != v:
                            d[i][k] = v
                            changed = True
                if changed:
                    _write_cache(d)
                m["err"] = ""
                have = set(d["BTC-USDT"]) & set(d["XAUT-USDT"])
                log.info("OKX BTC/XAUT 日 K：共 %d 日，最新 %s", len(have),
                         str(np.datetime64(max(have), "ms").astype("datetime64[D]")) if have else None)
            except Exception as e:  # noqa: BLE001 —— 失败开放：只用已有缓存
                m["err"] = str(e)[:300]
                log.warning("OKX BTC/XAUT 日 K 拉取失败（闸门失败开放，用已有缓存 %d 日）：%s", len(have), e)
        ks = np.array(sorted(set(d["BTC-USDT"]) & set(d["XAUT-USDT"])), dtype="int64")
        bc = np.array([d["BTC-USDT"][k] for k in ks], dtype=float)
        xc = np.array([d["XAUT-USDT"][k] for k in ks], dtype=float)
    return ks, bc, xc


def last_error() -> str:
    return str((_MEM.get("bg") or {}).get("err") or "")


def _roll_corr(a: np.ndarray, b: np.ndarray, n: int) -> np.ndarray:
    """长度 n 的滑窗 Pearson 相关（含当日），窗口内全部有限才计算，否则 NaN（与 pandas rolling(n, min_periods=n).corr 同口径）。"""
    out = np.full(a.shape, np.nan)
    if a.size < n:
        return out
    for i in range(n - 1, a.size):
        x = a[i - n + 1:i + 1]
        y = b[i - n + 1:i + 1]
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            continue
        xm, ym = x - x.mean(), y - y.mean()
        den = np.sqrt((xm * xm).sum() * (ym * ym).sum())
        if den > 0:
            out[i] = float((xm * ym).sum() / den)
    return out


def _roll_mean(a: np.ndarray, n: int) -> np.ndarray:
    out = np.full(a.shape, np.nan)
    if a.size < n:
        return out
    bad = ~np.isfinite(a)
    cb = np.cumsum(np.r_[0, bad.astype(int)])
    cs = np.cumsum(np.r_[0.0, np.where(bad, 0.0, a)])
    s = cs[n:] - cs[:-n]
    nb = cb[n:] - cb[:-n]
    out[n - 1:] = np.where(nb == 0, s / n, np.nan)
    return out


def flag_series(day_ms, btc_close, xaut_close, corr_w: int = 90, trend_n: int = 90):
    """按连续 UTC 日历展开 → (日历日毫秒, rho, M, flag)。缺失日 → NaN（不补）。"""
    ks = np.asarray(day_ms, dtype="int64")
    if ks.size == 0:
        e = np.zeros(0)
        return np.zeros(0, "int64"), e, e.copy(), e.copy()
    grid = np.arange(int(ks.min()), int(ks.max()) + D_MS, D_MS, dtype="int64")
    pos = ((ks - grid[0]) // D_MS).astype(int)
    B_ = np.full(grid.shape, np.nan)
    X_ = np.full(grid.shape, np.nan)
    B_[pos] = np.asarray(btc_close, float)
    X_[pos] = np.asarray(xaut_close, float)
    B_[~(B_ > 0)] = np.nan
    X_[~(X_ > 0)] = np.nan
    with np.errstate(divide="ignore", invalid="ignore"):
        rb = np.r_[np.nan, np.diff(np.log(B_))]
        rx = np.r_[np.nan, np.diff(np.log(X_))]
    rho = _roll_corr(rb, rx, int(corr_w))
    ma = _roll_mean(rho, int(trend_n))
    f = np.where(np.isfinite(ma) & np.isfinite(rho), (rho > ma).astype(float), np.nan)
    return grid, rho, ma, f


def flag_at(query_ms, day_ms, btc_close, xaut_close, corr_w: int = 90, trend_n: int = 90, stale_days: float = 3.0) -> np.ndarray:
    """对每个查询时间 t 返回 known ≤ t 的最新一日 flag（known = 日 + 24h）；不可用 / 过旧 → NaN。"""
    q = np.asarray(query_ms, dtype="int64").reshape(-1)
    out = np.full(q.shape, np.nan)
    grid, _, _, f = flag_series(day_ms, btc_close, xaut_close, corr_w, trend_n)
    if grid.size == 0 or q.size == 0:
        return out
    known = grid + LAG_MS
    j = np.searchsorted(known, q, side="right") - 1
    ok = j >= 0
    jj = np.clip(j, 0, None)
    ok &= (q - known[jj]) <= float(stale_days) * D_MS
    out[ok] = f[jj[ok]]
    return out


def gate_cfg(st: dict) -> dict:
    return {"enabled": bool(st.get("btcgold_gate_enabled", False)),
            "corr_w": int(st.get("btcgold_gate_corr_w", 90) or 90),
            "trend_n": int(st.get("btcgold_gate_trend_n", 90) or 90),
            "stale_days": float(st.get("btcgold_gate_stale_days", 3.0) or 3.0)}


def block_mask(st: dict, open_ms, day_ms=None, btc_close=None, xaut_close=None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """回测 / 引擎共用：对一组信号 K 线开盘时间返回 (拦新开多, 拦新开空, flag)。闸门关闭时全 False；NaN 不拦。
    cap_short_off：flag = 1（BTC-黄金相关高于其均线）拦新开空；从不拦多。"""
    g = gate_cfg(st)
    q = np.asarray(open_ms, dtype="int64").reshape(-1)
    z = np.zeros(q.shape, dtype=bool)
    if not g["enabled"]:
        return z, z.copy(), np.full(q.shape, np.nan)
    if day_ms is None:
        day_ms, btc_close, xaut_close = series()
    f = flag_at(q, day_ms, btc_close, xaut_close, g["corr_w"], g["trend_n"], g["stale_days"])
    return z, np.isfinite(f) & (f > 0.5), f


def state(st: dict, signal_open_ms: int | None) -> dict:
    """引擎用：最近已收盘信号 K 线开盘时间上的闸门状态（含最新已知日与失败开放原因）。"""
    g = gate_cfg(st)
    out = {"enabled": g["enabled"], "corr_w": g["corr_w"], "trend_n": g["trend_n"], "flag": None, "block_long": False,
           "block_short": False, "rho": None, "ma": None, "day": None, "known_from": None, "eval_open_ms": signal_open_ms,
           "n_days": 0, "latest_day": None, "fail_open": "", "error": ""}
    if not g["enabled"]:
        return out
    try:
        ks, bc, xc = series()
        out["n_days"], out["error"] = int(ks.size), last_error()
        if ks.size:
            out["latest_day"] = str(np.datetime64(int(ks[-1]), "ms").astype("datetime64[D]"))
        if signal_open_ms is None:
            out["fail_open"] = "无信号 K 线时间"
            log.warning("BTC-黄金相关闸门失败开放：%s", out["fail_open"])
            return out
        t = int(signal_open_ms)
        grid, rho, ma, _ = flag_series(ks, bc, xc, g["corr_w"], g["trend_n"])
        known = grid + LAG_MS
        j = int(np.searchsorted(known, t, side="right") - 1) if grid.size else -1
        if j >= 0:
            out["rho"] = round(float(rho[j]), 4) if rho[j] == rho[j] else None
            out["ma"] = round(float(ma[j]), 4) if ma[j] == ma[j] else None
            out["day"] = str(np.datetime64(int(grid[j]), "ms").astype("datetime64[D]"))
            out["known_from"] = str(np.datetime64(int(known[j]), "ms")) + "Z"
        bl, bs, f = block_mask(st, [t], ks, bc, xc)
        fv = float(f[0])
        out["flag"] = int(fv) if fv == fv else None
        out["block_long"], out["block_short"] = bool(bl[0]), bool(bs[0])
        if fv != fv:
            out["fail_open"] = ("无已收盘的 BTC/XAUT 日 K" if j < 0 else
                                f"最新已知日过旧（> {g['stale_days']:g} 天）" if (t - int(known[j])) > g["stale_days"] * D_MS else
                                "历史不足或窗口内缺日")
            log.warning("BTC-黄金相关闸门失败开放（不拦）：%s；缓存 %d 日；%s", out["fail_open"], ks.size, out["error"])
    except Exception as e:  # noqa: BLE001
        out["fail_open"] = f"异常：{e}"[:300]
        log.warning("BTC-黄金相关闸门失败开放（不拦）：%s", e)
    return out
