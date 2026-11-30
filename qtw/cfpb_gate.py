"""美国 CFPB 官方消费者投诉数据库「Virtual currency」诈骗投诉量体制闸门（可选，默认关闭；回测与模拟盘 / 实盘同一函数）。

想法：CFPB（美国消费者金融保护局）公开投诉库里，子产品 Virtual currency 中 Issue = "Fraud or scam" 的投诉量
      高于自身 90 日均值 = 散户受骗 / 交易所服务失灵潮（历史上滞后于散户狂热顶部）→ risk-off → 不新开多；
      低于均值 = 散户受损消退 → 不新开空（both 侧）。
数据（只用官方真实值，绝不补造）：CFPB Consumer Complaint Database 官方 API CSV 导出
      https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/?format=csv&product=Money transfer,
      virtual currency, or money service•Virtual currency&date_received_min=…（研究用官方全量 complaints.csv.zip，同口径）。
缓存：DATA_DIR/cfpb_vc_daily.csv（data/ 不入库）；每 12 小时刷新最近 400 天（运行中自动，无需重启），失败时用已有缓存并记日志。

公式（与研究脚本 scratch/cfpbcrypto4h/run.py 的 vcf28_trend_n90_both 同口径，docs/cfpb_crypto_complaints_gate_4h.md）：
  c_d     = Date received 为 UTC 日 d 的 Virtual currency「Fraud or scam」投诉数（无投诉的日历日记 0）
  S_d     = c 最近 window=28 个日历日之和（含 d），不足 → NaN
  M_d     = S 最近 trend_n=90 个值（含 d）的均值，不足 → NaN
  flag_d  = 1 若 S_d > M_d，否则 0
  可用时刻 known_d = d + 31 天 00:00 UTC（CFPB 在企业回复或 15 天后公布，保守多留一倍；没有逐日公布时点库）。
  闸门（both）：信号 K 线开盘时间 t 上取 known ≤ t 的最新一日 flag；flag = 1 时不新开多，flag = 0 时不新开空
        （已持同向仓位不动，只拦新开仓 / 反手）。
失败开放：取不到数据 / 最新已知日 known 早于 t − stale_days / 历史不足 → NaN → 不拦，并记录原因。
"""
from __future__ import annotations

import csv
import io
import logging
import threading
import time
import urllib.parse
import urllib.request

import numpy as np

from .paths import DATA_DIR

log = logging.getLogger(__name__)
API = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
PRODUCT = "Money transfer, virtual currency, or money service\u2022Virtual currency"
D_MS = 86_400_000
LAG_DAYS = 31
FETCH_DAYS = 400
REFRESH_SEC = 12 * 3600.0
RETRY_SEC = 1800.0
_LOCK = globals().get("_LOCK") or threading.Lock()  # 热加载重载本模块时沿用同一把锁
_MEM: dict = {}


def _path():
    return DATA_DIR / "cfpb_vc_daily.csv"


def _day_ms(s: str) -> int:
    return int(np.datetime64(s.strip()[:10], "ms").astype("int64"))


def parse_complaints_csv(text: str) -> tuple[dict[int, int], dict[int, int]]:
    """CFPB CSV（官方列名）→ ({日毫秒: VC 投诉数}, {日毫秒: VC「Fraud or scam」投诉数})；只数 Sub-product == Virtual currency。"""
    allc: dict[int, int] = {}
    fr: dict[int, int] = {}
    for row in csv.DictReader(io.StringIO(text)):
        if (row.get("Sub-product") or "") != "Virtual currency":
            continue
        d = row.get("Date received") or ""
        if not d[:2] in ("19", "20"):
            continue
        k = _day_ms(d)
        allc[k] = allc.get(k, 0) + 1
        if (row.get("Issue") or "") == "Fraud or scam":
            fr[k] = fr.get(k, 0) + 1
    return allc, fr


def _download(days: int = FETCH_DAYS) -> tuple[int, int, dict[int, int], dict[int, int]]:
    now = int(time.time() * 1000) // D_MS * D_MS
    d0 = now - int(days) * D_MS
    q = urllib.parse.urlencode({"format": "csv", "no_aggs": "true", "size": 20000, "product": PRODUCT,
                                "date_received_min": str(np.datetime64(d0, "ms").astype("datetime64[D]"))})
    req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "qtw/1.0", "Accept": "text/csv,*/*"})  # 浏览器 UA 会被 CDN 403
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read().decode("utf-8", "replace")
    if not raw.startswith("Date received"):
        raise RuntimeError("CFPB API 未返回 CSV")
    allc, fr = parse_complaints_csv(raw)
    if not allc:
        raise RuntimeError("CFPB API 返回 0 条 Virtual currency 投诉")
    return d0, now, allc, fr


def _read_cache() -> dict[int, tuple[int, int]]:
    p = _path()
    out: dict[int, tuple[int, int]] = {}
    if not p.exists():
        return out
    with open(p, newline="") as f:
        for row in csv.DictReader(f):
            try:
                out[int(row["day_ms"])] = (int(row["n_vc"]), int(row["n_vc_fraud"]))
            except (KeyError, ValueError):
                continue
    return out


def _write_cache(d: dict[int, tuple[int, int]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = _path().with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day_ms", "date_received", "n_vc", "n_vc_fraud"])
        w.writerows((k, str(np.datetime64(k, "ms").astype("datetime64[D]")), d[k][0], d[k][1]) for k in sorted(d))
    tmp.replace(_path())


def series(force: bool = False, fetch: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """返回 (连续 UTC 日毫秒 升序, 当日 VC「Fraud or scam」投诉数)。按需刷新；失败时返回已有真实数据（可能为空）。"""
    with _LOCK:
        m = _MEM.setdefault("cfpb", {"t": 0.0, "rows": None, "err": ""})
        d = m["rows"]
        if d is None:
            d = _read_cache()
            m["rows"] = d
        age = time.time() - float(m["t"] or 0)
        stale = (not d) or max(d) < int(time.time() * 1000) - 5 * D_MS
        if fetch and (force or age >= REFRESH_SEC or (stale and age >= RETRY_SEC)):
            m["t"] = time.time()
            try:
                d0, now, allc, fr = _download()
                # 下载窗口内的每个日历日都以官方最新计数覆盖（投诉在企业回复后陆续公布，计数会增加；无投诉日记 0）
                for k in range(d0, now + D_MS, D_MS):
                    d[k] = (int(allc.get(k, 0)), int(fr.get(k, 0)))
                _write_cache(d)
                m["err"] = ""
                log.info("CFPB Virtual currency 投诉：缓存 %d 天，最新日 %s", len(d),
                         str(np.datetime64(max(d), "ms").astype("datetime64[D]")) if d else None)
            except Exception as e:  # noqa: BLE001 —— 失败开放：只用已有缓存
                m["err"] = str(e)[:300]
                log.warning("CFPB 投诉拉取失败（闸门失败开放，用已有缓存 %d 天）：%s", len(d), e)
        if not d:
            return np.zeros(0, dtype="int64"), np.zeros(0, dtype=float)
        k0, k1 = min(d), max(d)
        ks = np.arange(k0, k1 + D_MS, D_MS, dtype="int64")
        vs = np.array([float(d[k][1]) if k in d else 0.0 for k in ks], dtype=float)
    return ks, vs


def last_error() -> str:
    return str((_MEM.get("cfpb") or {}).get("err") or "")


def flag_series(daily_counts, window: int = 28, trend_n: int = 90) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(S, M, flag)：S = 最近 window 日之和；M = S 最近 trend_n 个值均值；flag = 1.0 / 0.0，不足 → NaN（与 pandas rolling 同口径）。"""
    v = np.asarray(daily_counts, dtype=float)
    w, n = int(window), int(trend_n)
    s = np.full(v.shape, np.nan)
    if v.size >= w:
        c = np.cumsum(np.r_[0.0, v])
        s[w - 1:] = c[w:] - c[:-w]
    ma = np.full(v.shape, np.nan)
    if v.size >= w + n - 1:
        ss = s[w - 1:]
        c2 = np.cumsum(np.r_[0.0, ss])
        ma[w - 1 + n - 1:] = (c2[n:] - c2[:-n]) / n
    f = np.where(np.isfinite(ma) & np.isfinite(s), (s > ma).astype(float), np.nan)
    return s, ma, f


def flag_at(query_ms, day_ms, daily_counts, window: int = 28, trend_n: int = 90, stale_days: float = 10.0,
            lag_days: float = LAG_DAYS) -> np.ndarray:
    """对每个查询时间 t 返回 known ≤ t 的最新一日 flag（known = 日 + lag_days 天 00:00 UTC）；不可用 / 过旧 → NaN。"""
    q = np.asarray(query_ms, dtype="int64").reshape(-1)
    out = np.full(q.shape, np.nan)
    ob = np.asarray(day_ms, dtype="int64")
    if ob.size == 0 or q.size == 0:
        return out
    _, _, f = flag_series(daily_counts, window, trend_n)
    known = ob + int(round(float(lag_days) * D_MS))
    j = np.searchsorted(known, q, side="right") - 1
    ok = j >= 0
    jj = np.clip(j, 0, None)
    ok &= (q - known[jj]) <= float(stale_days) * D_MS
    out[ok] = f[jj[ok]]
    return out


def gate_cfg(st: dict) -> dict:
    return {"enabled": bool(st.get("cfpb_gate_enabled", False)),
            "window": int(st.get("cfpb_gate_window", 28) or 28),
            "trend_n": int(st.get("cfpb_gate_trend_n", 90) or 90),
            "stale_days": float(st.get("cfpb_gate_stale_days", 10.0) or 10.0)}


def block_mask(st: dict, open_ms, day_ms=None, daily_counts=None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """回测 / 引擎共用：对一组信号 K 线开盘时间返回 (拦新开多, 拦新开空, flag)。闸门关闭时全 False；NaN 不拦。"""
    g = gate_cfg(st)
    q = np.asarray(open_ms, dtype="int64").reshape(-1)
    z = np.zeros(q.shape, dtype=bool)
    if not g["enabled"]:
        return z, z.copy(), np.full(q.shape, np.nan)
    if day_ms is None:
        day_ms, daily_counts = series()
    f = flag_at(q, day_ms, daily_counts, g["window"], g["trend_n"], g["stale_days"])
    return np.isfinite(f) & (f > 0.5), np.isfinite(f) & (f < 0.5), f


def state(st: dict, signal_open_ms: int | None) -> dict:
    """引擎用：最近已收盘信号 K 线开盘时间上的闸门状态（含最新已知日与失败开放原因）。"""
    g = gate_cfg(st)
    out = {"enabled": g["enabled"], "window": g["window"], "trend_n": g["trend_n"], "flag": None, "block_long": False,
           "block_short": False, "s": None, "ma": None, "day": None, "known_from": None, "eval_open_ms": signal_open_ms,
           "n_days": 0, "latest_day": None, "fail_open": "", "error": ""}
    if not g["enabled"]:
        return out
    try:
        ob, vs = series()
        out["n_days"], out["error"] = int(ob.size), last_error()
        if ob.size:
            out["latest_day"] = str(np.datetime64(int(ob[-1]), "ms").astype("datetime64[D]"))
        if signal_open_ms is None:
            out["fail_open"] = "无信号 K 线时间"
            log.warning("CFPB 投诉闸门失败开放：%s", out["fail_open"])
            return out
        t = int(signal_open_ms)
        known = ob + int(round(LAG_DAYS * D_MS))
        j = int(np.searchsorted(known, t, side="right") - 1) if ob.size else -1
        if j >= 0:
            s, ma, _ = flag_series(vs, g["window"], g["trend_n"])
            out["s"] = float(s[j]) if s[j] == s[j] else None
            out["ma"] = round(float(ma[j]), 2) if ma[j] == ma[j] else None
            out["day"] = str(np.datetime64(int(ob[j]), "ms").astype("datetime64[D]"))
            out["known_from"] = str(np.datetime64(int(known[j]), "ms")) + "Z"
        bl, bs, f = block_mask(st, [t], ob, vs)
        fv = float(f[0])
        out["flag"] = int(fv) if fv == fv else None
        out["block_long"], out["block_short"] = bool(bl[0]), bool(bs[0])
        if fv != fv:
            out["fail_open"] = ("无已公布的 CFPB 投诉数据" if j < 0 else
                                f"最新已知日过旧（> {g['stale_days']:g} 天）" if (t - int(known[j])) > g["stale_days"] * D_MS else
                                "历史不足")
            log.warning("CFPB 投诉闸门失败开放（不拦）：%s；缓存 %d 天；%s", out["fail_open"], ob.size, out["error"])
    except Exception as e:  # noqa: BLE001
        out["fail_open"] = f"异常：{e}"[:300]
        log.warning("CFPB 投诉闸门失败开放（不拦）：%s", e)
    return out
