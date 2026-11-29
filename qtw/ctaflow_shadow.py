"""影子子账本 #27 cta_flow_follow_1h：趋势跟随资金（CTA）仓位代理 24h 快速换仓 → 逐币永续顺势，持有 48h（只记录，纸面）。

* 研究：docs/cta_trend_follower_flow_shock_event_1h.md，output/research_cta_trend_follower_flow_shock_event_1h.csv。
  预注册先验 coin_W24_k1.0_follow_H48 在 OKX d8 / 未调参 new8 的 deep·test·post 与 Gate post / 全窗 8/8 为正，压力费 post 仍为正，
  胜过随机同币时点安慰剂（OKX 全段 98.5 分位）与 ±168h 平移；但 OKX post t 仅 0.72、post 月份 4/9、k 邻域（0.8 / 1.2）崩，
  按预注册规则只能「弱观察」→ 只做纸面影子前向检验，不进默认、不碰实盘。
* 默认关闭；只有进程环境变量 QTW_SHADOW_CTAFLOW=1 时才启动线程（本机只在 8788 paper-default 打开）。
  测试 / 安全模式（QTW_FORBID_LIVE=1）下永不启动、不访问网络。
* 不碰默认 1000U 账本（engine._BOOK）、不下任何真实 / 交易所模拟单、不经过实盘闸门。
* 信号（与 scratch/ctaflow1h/run.py 同口径，OKX 官方 1h 永续已收盘 K 线）：r = ln(C_t/C_{t−1})；σ = r 在 t−168…t−1 的样本标准差（≥120）；
  对 L ∈ {24, 72, 168, 336, 720}：s_L = clip((ln C_t − ln C_{t−L}) / (σ·√L), −1, 1)；P_t = 五个 s_L 的均值；F = P_t − P_{t−24}。
  |F| ≥ 1.0 且该币无持仓 → 下一根开盘（整点后按 OKX 官方实时价）按 sign(F) 开永续，持有 48h 后吃单平仓。
* 仓位：每笔名义 0.125 × 当前权益（8 币满仓总名义 1.0×）。费用 taker 5.1 bps 每边；资金费不计（与其他影子一致，回测含资金费）。
* 停机：触发那根收盘后超过 1 根才恢复 → 不晚补开，只记 missed_downtime；到期持仓重启后按第一笔可用价补平。
数据存 SQLite 表 shadow_books（sid = cta_flow_follow_1h，data/，不入库）。
"""
from __future__ import annotations

import json
import logging
import math
import os
import threading
import time
import urllib.request

from . import downtime as DT
from . import logtable as LT
from .timeutil import iso, utcnow

log = logging.getLogger(__name__)

SID = "cta_flow_follow_1h"
NO = 27
NAME = "趋势跟随资金仓位代理 24h 快速换仓顺势（短线 1h，影子·弱观察）"
START_EQ = 1000.0
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "AVAXUSDT")
HORIZONS = (24, 72, 168, 336, 720)
SIG_W = 168
SIG_MIN = 120
W = 24
K = 1.0
HOLD_H = 48
PER_TRADE = 0.125
FEE_TAKER = 0.00051
CHECK_SEC = 30
HR = 3_600_000
NEED = max(HORIZONS) + W + SIG_W + 2   # 需要的已收盘根数
OPEN_HEADERS = ["币种", "方向", "金额(U)", "开仓价"]
CLOSE_HEADERS = ["币种", "方向", "开仓价", "平仓价", "盈亏(U)"]

_LOCK = threading.RLock()
_STATE: dict = {"book": None, "thread": None, "running": False, "last_check": None, "last_error": "", "checks": 0, "cache": {}}
_STOP = threading.Event()


def _iso_ms(ms: int) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- 纯函数（可离线测试）
def position_proxy(closes: list[float], end: int | None = None) -> float | None:
    """closes 升序的已收盘 1h 收盘价；返回第 end 根（默认最后一根）的 P（[-1,1]）或 None（历史不足）。"""
    n = len(closes) if end is None else end + 1
    i = n - 1
    if i < max(HORIZONS) or i < SIG_W:
        return None
    lc = [math.log(float(c)) if c and float(c) > 0 else float("nan") for c in closes[: n]]
    rs = [lc[j] - lc[j - 1] for j in range(i - SIG_W, i)]   # r_{i-168} … r_{i-1}
    rs = [x for x in rs if math.isfinite(x)]
    if len(rs) < SIG_MIN:
        return None
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (len(rs) - 1))
    if not sd > 0:
        return None
    s = []
    for L in HORIZONS:
        R = lc[i] - lc[i - L]
        if not math.isfinite(R):
            return None
        s.append(max(-1.0, min(1.0, R / (sd * math.sqrt(L)))))
    return sum(s) / len(s)


def flow(closes: list[float], end: int | None = None) -> float | None:
    """F = P_end − P_{end−W}。"""
    n = len(closes) if end is None else end + 1
    a = position_proxy(closes, n - 1)
    b = position_proxy(closes, n - 1 - W)
    if a is None or b is None:
        return None
    return a - b


def signal(closes: list[float]) -> int:
    f = flow(closes)
    if f is None or abs(f) < K:
        return 0
    return 1 if f > 0 else -1


def new_book() -> dict:
    return {"sid": SID, "start_equity": START_EQ, "realized": START_EQ, "positions": {}, "trades": [], "fees": 0.0,
            "created_at": iso(utcnow()), "last_decision": None, "venue": "okx", "marks": {}, "hour": None,
            "signals": [], "skips": [], "missed": []}


def equity(b: dict) -> float:
    u = 0.0
    for s, p in b["positions"].items():
        m = float((b["marks"].get(s) or {}).get("px", p["entry"]))
        u += (1 if p["side"] == "long" else -1) * p["qty"] * (m - p["entry"])
    return b["realized"] + u


def open_pos(b: dict, s: str, d: int, px: float, now_ms: int, trig_open_ms: int, f: float) -> list | None:
    if s in b["positions"] or not px > 0 or d == 0:
        return None
    per = PER_TRADE * equity(b)
    if per <= 1.0:
        return None
    fee = per * FEE_TAKER
    b["realized"] -= fee
    b["fees"] += fee
    side = "long" if d > 0 else "short"
    entry_open = int(trig_open_ms) + HR
    b["positions"][s] = {"symbol": s, "side": side, "market": "perp", "qty": per / px, "entry": float(px), "stop": None,
                         "notional": per, "fee_in": fee, "entry_time": _iso_ms(now_ms), "venue": "okx", "strategy": SID,
                         "signal_bar": _iso_ms(trig_open_ms), "flow": round(float(f), 4), "exit_due_ms": entry_open + HOLD_H * HR}
    b["marks"][s] = {"px": float(px), "t": _iso_ms(now_ms)}
    return [s, ("开多" if d > 0 else "开空") + "·永续", f"{per:.1f}", f"{px:.6g}"]


def step_exits(b: dict, now_ms: int, price) -> list[list]:
    rows = []
    for s in list(b["positions"]):
        p = b["positions"][s]
        if now_ms < int(p["exit_due_ms"]):
            continue
        try:
            px = float(price(p["venue"], s))
        except Exception as e:  # noqa: BLE001
            log.warning("#27 %s 平仓取价失败，下次再试：%s", s, e)
            continue
        if not px > 0:
            continue
        b["positions"].pop(s)
        od = DT.overdue_info(int(p["exit_due_ms"]), now_ms, HR)
        late = od is not None and od["overdue_bars"] >= 1
        sg = 1 if p["side"] == "long" else -1
        fee = abs(p["qty"] * px) * FEE_TAKER
        g = sg * p["qty"] * (px - p["entry"])
        b["realized"] += g - fee
        b["fees"] += fee
        pnl = g - fee - p["fee_in"]
        b["marks"].pop(s, None)
        reason = f"持有期满 {HOLD_H}h" + (f"（到期 {_iso_ms(p['exit_due_ms'])}，晚 {od['overdue_bars']} 根离场）" if late else "")
        b["trades"].append({**p, "exit_time": _iso_ms(now_ms), "exit_price": px, "exit_reason": reason, "fee_out": fee,
                            "pnl_usdt": pnl, "return_pct": pnl / p["notional"] if p["notional"] else 0.0, "status": "closed"})
        rows.append([s, ("平多" if sg > 0 else "平空") + "·永续", f"{p['entry']:.6g}", f"{px:.6g}", f"{pnl:+.2f}"])
    return rows


def scan_missed(rows: list[list], hours: list[int], busy_until: int = 0) -> list[dict]:
    """停机缺口补扫（纯函数）：rows = [ts, close] 升序；hours = 停机期间本该判定的触发 K 线开盘时刻。只返回记录，绝不补记成交。"""
    out = []
    ts = [int(r[0]) for r in rows]
    cs = [float(r[1]) for r in rows]
    for h in sorted(hours):
        if h < busy_until or h not in ts:
            continue
        k = ts.index(h)
        f = flow(cs, k)
        if f is not None and abs(f) >= K:
            out.append({"trigger": _iso_ms(h), "flow": round(f, 4), "dir": 1 if f > 0 else -1, "src": "okx_official_1h"})
            busy_until = h + HR + HOLD_H * HR
    return out


def log_text(opens: list[list], closes: list[list]) -> str:
    tag = f"影子子账本 {SID}（#{NO}，不计入主账本）"
    parts = []
    if closes:
        parts.append(LT.block(f"{tag} 平仓", CLOSE_HEADERS, closes))
    if opens:
        parts.append(LT.block(f"{tag} 开仓", OPEN_HEADERS, opens))
    return "".join(parts)


# ---------------------------------------------------------------- 网络（只在线程里用；测试不走这里）
def _get(url: str, timeout: float = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _rows(d) -> list[list]:
    return [[int(r[0]), float(r[4])] for r in (d.get("data") or []) if str(r[8]) == "1"]


def candles_live(sym: str) -> list[list]:
    """OKX 官方 1h 永续已收盘 K 线 [ts, close] 升序；内存缓存，首次 / 缺口时用 history-candles 补到 NEED 根。"""
    inst = sym.replace("USDT", "-USDT-SWAP")
    cache = _STATE["cache"].setdefault(sym, {})
    for ts, c in _rows(_get(f"https://www.okx.com/api/v5/market/candles?instId={inst}&bar=1H&limit=300")):
        cache[ts] = c
    ts_sorted = sorted(cache)
    need_back = len(ts_sorted) < NEED or any(b - a != HR for a, b in zip(ts_sorted, ts_sorted[1:]))
    tries = 0
    while need_back and tries < 15:
        tries += 1
        oldest = min(cache)
        d = _get(f"https://www.okx.com/api/v5/market/history-candles?instId={inst}&bar=1H&limit=100&after={oldest}")
        got = _rows(d)
        if not got:
            break
        for ts, c in got:
            cache[ts] = c
        time.sleep(0.15)
        need_back = len(cache) < NEED
    keep = sorted(cache)[-(NEED + 200):]
    for t in list(cache):
        if t < keep[0]:
            cache.pop(t)
    return [[t, cache[t]] for t in keep]


def price_live(venue: str, symbol: str) -> float:
    from .market import get_client
    return float(get_client(venue).quote(symbol, "perp").price)


# ---------------------------------------------------------------- 持久化 + 线程
def _db_load() -> dict:
    from . import db
    db.execute("CREATE TABLE IF NOT EXISTS shadow_books (sid TEXT PRIMARY KEY, state TEXT NOT NULL, updated_at TEXT NOT NULL)")
    r = db.query("SELECT state FROM shadow_books WHERE sid=?", (SID,))
    return json.loads(r[0]["state"]) if r else new_book()


def _db_save(b: dict) -> None:
    from . import db
    for k, n in (("signals", 200), ("skips", 200), ("trades", 400)):
        if len(b.get(k) or []) > n:
            if k == "trades":
                cut = b[k][:-n]
                b["trimmed_pnl"] = float(b.get("trimmed_pnl", 0.0)) + sum(float(t["pnl_usdt"]) for t in cut)
                b["trimmed_n"] = int(b.get("trimmed_n", 0)) + len(cut)
            b[k] = b[k][-n:]
    db.execute("INSERT OR REPLACE INTO shadow_books(sid,state,updated_at) VALUES(?,?,?)", (SID, json.dumps(b), iso(utcnow())))


def book() -> dict:
    with _LOCK:
        if _STATE["book"] is None:
            _STATE["book"] = _db_load()
        return _STATE["book"]


def enabled() -> bool:
    return os.environ.get("QTW_SHADOW_CTAFLOW") == "1" and os.environ.get("QTW_FORBID_LIVE") != "1"


def _new_hour(b: dict, hour_ms: int, now_ms: int) -> list[list]:
    """整点：判定刚收盘的那根（开盘 hour_ms − 1h），触发即按实时价开仓；缺口只记 missed_downtime。"""
    opens = []
    prev = b.get("hour")
    trig = hour_ms - HR
    for s in SYMBOLS:
        try:
            rows = candles_live(s)
        except Exception as e:  # noqa: BLE001
            log.warning("#27 %s 取 1h K 线失败：%s", s, e)
            continue
        if prev is not None and int(hour_ms) - int(prev) > HR:
            gap = list(range(int(prev), trig, HR))
            p = b["positions"].get(s)
            for m in scan_missed(rows, gap, int(p["exit_due_ms"]) if p else 0):
                if DT.record_missed(b, {"symbol": s, **m, "logged_at": _iso_ms(now_ms)}):
                    log.info("影子子账本 %s（#%d）停机错过：%s 触发 %s UTC flow %+.3f（missed_downtime，不补记成交）",
                             SID, NO, s, m["trigger"], m["flow"])
        if not rows or rows[-1][0] != trig:
            b.setdefault("skips", []).append({"symbol": s, "reason": "最新已收盘 K 线不是上一小时", "at": _iso_ms(now_ms)})
            continue
        cs = [r[1] for r in rows]
        f = flow(cs)
        if f is None or abs(f) < K:
            continue
        d = 1 if f > 0 else -1
        b.setdefault("signals", []).append({"symbol": s, "trigger": _iso_ms(trig), "flow": round(f, 4), "dir": d, "at": _iso_ms(now_ms)})
        if s in b["positions"]:
            continue
        if DT.entry_stale(trig, now_ms, HR):
            DT.record_missed(b, {"symbol": s, "trigger": _iso_ms(trig), "flow": round(f, 4), "dir": d, "logged_at": _iso_ms(now_ms)})
            continue
        try:
            px = price_live("okx", s)
        except Exception as e:  # noqa: BLE001
            log.warning("#27 %s 开仓取价失败：%s", s, e)
            continue
        r = open_pos(b, s, d, px, now_ms, trig, f)
        if r:
            opens.append(r)
    b["hour"] = int(hour_ms)
    return opens


def _loop() -> None:
    while not _STOP.is_set():
        try:
            now_ms = int(time.time() * 1000)
            hour_ms = now_ms // HR * HR
            opens: list = []
            with _LOCK:
                b = book()
                if b.get("hour") != hour_ms and now_ms - hour_ms >= 20_000:  # 整点后 20s 再取，确保上一根已 confirm
                    opens += _new_hour(b, hour_ms, now_ms)
                closes = step_exits(b, now_ms, price_live)
                for s, p in b["positions"].items():
                    try:
                        b["marks"][s] = {"px": price_live(p["venue"], s), "t": iso(utcnow())}
                    except Exception:  # noqa: BLE001
                        pass
                b["last_decision"] = {"at": iso(utcnow()), "positions": len(b["positions"])}
                _db_save(b)
            _STATE["checks"] += 1
            _STATE["last_check"] = iso(utcnow())
            txt = log_text(opens, closes)
            if txt.strip():
                log.info("%s", txt)
            _STATE["last_error"] = ""
        except Exception as e:  # noqa: BLE001
            _STATE["last_error"] = str(e)[:300]
            log.warning("影子子账本 %s 检查失败：%s", SID, e)
        _STOP.wait(CHECK_SEC)


def start() -> bool:
    if not enabled() or (_STATE["thread"] and _STATE["thread"].is_alive()):
        return False
    _STOP.clear()
    t = threading.Thread(target=_loop, name="shadow-ctaflow", daemon=True)
    _STATE["thread"], _STATE["running"] = t, True
    t.start()
    log.info("影子子账本 %s（#%d）已启动：CTA 仓位代理 W%d |F|≥%.1f 顺势逐币永续，持有 %dh", SID, NO, W, K, HOLD_H)
    return True


def stop() -> None:
    _STOP.set()
    _STATE["running"] = False


def status() -> dict:
    b = book() if enabled() or _STATE["book"] is not None else None
    base = {"sid": SID, "no": NO, "name": NAME, "enabled": enabled(),
            "running": bool(_STATE["thread"] and _STATE["thread"].is_alive()), "last_check": _STATE["last_check"],
            "checks": _STATE["checks"], "last_error": _STATE["last_error"],
            "params": {"horizons": list(HORIZONS), "sig_w": SIG_W, "w": W, "k": K, "hold_h": HOLD_H, "per_trade": PER_TRADE,
                       "fee_taker": FEE_TAKER, "symbols": list(SYMBOLS)}}
    if b is None:
        return base
    return {**base, "equity": equity(b), "start_equity": b["start_equity"], "positions": list(b["positions"].values()),
            "realized": b["realized"], "fees": b["fees"], "closed": len(b["trades"]) + int(b.get("trimmed_n", 0)),
            "recent_trades": b["trades"][-20:][::-1], "signals": (b.get("signals") or [])[-20:],
            "skips": (b.get("skips") or [])[-20:], "missed_downtime": (b.get("missed") or [])[-20:],
            "last_decision": b.get("last_decision")}
