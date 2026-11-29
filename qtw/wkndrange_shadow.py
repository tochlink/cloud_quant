"""影子子账本 #29 weekend_range_fade_1h：周末（周六 00:00 ~ 周日 23:00 UTC）8 币篮子区间被周一 ~ 周三首次突破 0.5 倍区间宽 → 反向做 8 币篮子，持有 24h（只记录，纸面）。

* 研究：docs/weekend_range_breakout_event_1h.md，output/research_weekend_range_breakout_event_1h.csv（预注册 36 格 sha f83d8ddd）。
  预注册先验 btc_b0.25_follow_H24（顺突破）0/8、回退 basket_b0_fade_H12 4/8 → 否决；同族非先验 basket_b0.5_fade_H24 8/8：
  OKX d8 deep（<2024-10-21）+31.0 bps / test +115.9 / post +97.4，未调参 new8 +43.6 / +85.6 / +91.9，Gate post +97.4、窗口 +97.3，
  压力费 15.1 bps 全部切片为正；随机周一~周三时点安慰剂 OKX test/post 99/97 分位；结构安慰剂（周二+周三区间 → 周四~周六突破）全部为负；
  但 post 只 22 笔、t 1.23（预注册弱观察要求 ≥1.5，未达到）、2024 年 −24 bps、单笔最差 −1079 → 低于弱观察，只做纸面影子前向检验，不进默认、不碰实盘。
* 默认关闭；只有进程环境变量 QTW_SHADOW_WKNDRANGE=1 时才启动线程（本机只在 8788 paper-default 打开）。
  测试 / 安全模式（QTW_FORBID_LIVE=1）下永不启动、不访问网络。
* 不碰默认 1000U 账本、不下任何真实 / 交易所模拟单、不经过实盘闸门。
* 信号（与 scratch/wkndrange1h/run.py 同口径，OKX 官方 1h 永续已收盘 K 线）：x_t = 8 币 ln(收盘) 的均值；
  WH / WL = 上周六 00:00 ~ 周日 23:00 UTC 48 根 x 的最高 / 最低（≥44 根有效），W = WH − WL；
  周一 00:00 ~ 周三 23:00 UTC 每根收盘：x > WH + 0.5W（向上破）或 x < WL − 0.5W（向下破）的本周第一根 = 事件（每周最多一次）。
  向上破 → 下一根开盘（整点后按 OKX 官方实时价）做空 8 币；向下破 → 做多 8 币；持有 24h 后吃单平仓；持仓期间的事件跳过。
* 仓位：每币名义 0.125 × 当前权益（8 币合计 1.0×）。费用 taker 5.1 bps 每边；资金费不计（回测含资金费）。
* 停机：触发那根收盘后超过 1 根才恢复 → 不晚补开，只记 missed_downtime；到期持仓重启后按第一笔可用价补平。
数据存 SQLite 表 shadow_books（sid = weekend_range_fade_1h，data/，不入库）。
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

SID = "weekend_range_fade_1h"
NO = 29
NAME = "周末区间首次突破 → 反向 8 币篮子（短线 1h，影子·低于弱观察）"
START_EQ = 1000.0
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "AVAXUSDT")
B = 0.5
HOLD_H = 24
PER_TRADE = 0.125
FEE_TAKER = 0.00051
CHECK_SEC = 30
HR = 3_600_000
WK = 7 * 24 * HR
MON0 = 1_641_168_000_000  # 2022-01-03 00:00 UTC（周一）
BRK_H = 72                # 周一 0 点起 72 根内（周一 ~ 周三）
RNG_MIN = 44              # 周末 48 根中至少 44 根有效（研究 count ≥ 0.9×48）
NEED = 48 + BRK_H + 2
OPEN_HEADERS = ["币种", "方向", "金额(U)", "开仓价"]
CLOSE_HEADERS = ["币种", "方向", "开仓价", "平仓价", "盈亏(U)"]

_LOCK = threading.RLock()
_STATE: dict = {"book": None, "thread": None, "running": False, "last_check": None, "last_error": "", "checks": 0, "cache": {}}
_STOP = threading.Event()


def _iso_ms(ms: int) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- 纯函数（可离线测试）
def how(ts_ms: int) -> int:
    """距本周一 00:00 UTC 的小时数（0..167）。"""
    return int(((int(ts_ms) - MON0) % WK) // HR)


def week_id(ts_ms: int) -> int:
    return int((int(ts_ms) - MON0) // WK)


def basket_x(closes: list) -> float | None:
    """一根的 8 币收盘（缺为 None）→ ln 收盘均值（与研究 nanmean 同口径）。"""
    v = [math.log(c) for c in closes if c and c > 0]
    return sum(v) / len(v) if v else None


def weekend_range(xs: dict[int, float | None], ts_ms: int) -> tuple[float, float] | None:
    """xs: 1h 开盘时间 → x；返回 ts 所在周之前那个周末（周六 0 点 ~ 周日 23 点）的 (WH, WL)。"""
    mon = MON0 + week_id(ts_ms) * WK
    vals = [xs.get(mon - 48 * HR + k * HR) for k in range(48)]
    vals = [v for v in vals if v is not None]
    if len(vals) < RNG_MIN:
        return None
    return max(vals), min(vals)


def first_break(xs: dict[int, float | None], ts_ms: int) -> int:
    """ts 那根（已收盘）是否本周第一次突破：返回 +1 向上 / −1 向下 / 0 否。本周此前已突破过 → 0。"""
    h = how(ts_ms)
    if h >= BRK_H:
        return 0
    r = weekend_range(xs, ts_ms)
    if r is None:
        return 0
    wh, wl = r
    w = wh - wl
    mon = MON0 + week_id(ts_ms) * WK
    for k in range(h + 1):
        x = xs.get(mon + k * HR)
        if x is None:
            continue
        d = 1 if x > wh + B * w else (-1 if x < wl - B * w else 0)
        if d:
            return d if k == h else 0
    return 0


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


def open_basket(b: dict, brk: int, prices: dict, now_ms: int, trig_open_ms: int) -> list[list]:
    """brk = +1 向上破 → 做空 8 币；−1 向下破 → 做多；已有任何持仓则不开。"""
    if b["positions"] or brk not in (1, -1):
        return []
    side = "short" if brk > 0 else "long"
    eq = equity(b)
    per = PER_TRADE * eq
    if per <= 1.0:
        return []
    rows = []
    entry_open = int(trig_open_ms) + HR
    for s in SYMBOLS:
        px = prices.get(s)
        if not px or not px > 0:
            continue
        fee = per * FEE_TAKER
        b["realized"] -= fee
        b["fees"] += fee
        b["positions"][s] = {"symbol": s, "side": side, "market": "perp", "qty": per / px, "entry": float(px), "stop": None,
                             "notional": per, "fee_in": fee, "entry_time": _iso_ms(now_ms), "venue": "okx", "strategy": SID,
                             "signal_bar": _iso_ms(trig_open_ms), "break": "up" if brk > 0 else "down",
                             "exit_due_ms": entry_open + HOLD_H * HR}
        b["marks"][s] = {"px": float(px), "t": _iso_ms(now_ms)}
        rows.append([s, ("开空" if side == "short" else "开多") + "·永续", f"{per:.1f}", f"{px:.6g}"])
    return rows


def step_exits(b: dict, now_ms: int, price) -> list[list]:
    rows = []
    for s in list(b["positions"]):
        p = b["positions"][s]
        if now_ms < int(p["exit_due_ms"]):
            continue
        try:
            px = float(price(p["venue"], s))
        except Exception as e:  # noqa: BLE001
            log.warning("#29 %s 平仓取价失败，下次再试：%s", s, e)
            continue
        if not px > 0:
            continue
        b["positions"].pop(s)
        od = DT.overdue_info(int(p["exit_due_ms"]), now_ms, HR)
        late = od is not None and od["overdue_bars"] >= 1
        fee = abs(p["qty"] * px) * FEE_TAKER
        sg = 1 if p["side"] == "long" else -1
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


def log_text(opens: list[list], closes: list[list], brk: int | None = None) -> str:
    tag = f"影子子账本 {SID}（#{NO}，不计入主账本）"
    parts = []
    if closes:
        parts.append(LT.block(f"{tag} 平仓", CLOSE_HEADERS, closes))
    if opens:
        parts.append(LT.block(f"{tag} 开仓" + ("（周末区间向上破 → 反向做空）" if brk == 1 else "（周末区间向下破 → 反向做多）"), OPEN_HEADERS, opens))
    return "".join(parts)


# ---------------------------------------------------------------- 网络（只在线程里用；测试不走这里）
def _get(url: str, timeout: float = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _rows(d) -> list[list]:
    return [[int(r[0]), float(r[4])] for r in (d.get("data") or []) if str(r[8]) == "1"]


def candles_live(sym: str) -> dict:
    """OKX 官方 1h 永续已收盘 K 线 {ts: close}；内存缓存，首次用 candles(300) 足够 NEED 根。"""
    inst = sym.replace("USDT", "-USDT-SWAP")
    cache = _STATE["cache"].setdefault(sym, {})
    for ts, c in _rows(_get(f"https://www.okx.com/api/v5/market/candles?instId={inst}&bar=1H&limit=300")):
        cache[ts] = c
    keep = sorted(cache)[-(NEED + 100):]
    for t in list(cache):
        if t < keep[0]:
            cache.pop(t)
    return dict(cache)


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
    return os.environ.get("QTW_SHADOW_WKNDRANGE") == "1" and os.environ.get("QTW_FORBID_LIVE") != "1"


def _new_hour(b: dict, hour_ms: int, now_ms: int) -> tuple[list[list], int | None]:
    trig = hour_ms - HR
    b["hour"] = int(hour_ms)
    if how(trig) >= BRK_H:
        return [], None
    ser = {}
    for s in SYMBOLS:
        try:
            ser[s] = candles_live(s)
        except Exception as e:  # noqa: BLE001
            log.warning("#29 %s 取 1h K 线失败：%s", s, e)
            ser[s] = {}
    if sum(1 for s in SYMBOLS if trig in ser[s]) < 6:
        b.setdefault("skips", []).append({"reason": "上一小时已收盘 K 线不足 6 币", "at": _iso_ms(now_ms)})
        return [], None
    ts = [trig - (NEED - 1 - k) * HR for k in range(NEED)]
    xs = {t: basket_x([ser[s].get(t) for s in SYMBOLS]) for t in ts}
    brk = first_break(xs, trig)
    if not brk:
        return [], None
    b.setdefault("signals", []).append({"break": "up" if brk > 0 else "down", "trigger": _iso_ms(trig), "at": _iso_ms(now_ms)})
    if b["positions"]:
        return [], None
    if DT.entry_stale(trig, now_ms, HR):
        DT.record_missed(b, {"symbol": "BASKET8", "trigger": _iso_ms(trig), "break": brk, "logged_at": _iso_ms(now_ms)})
        return [], None
    prices = {}
    for s in SYMBOLS:
        try:
            prices[s] = price_live("okx", s)
        except Exception as e:  # noqa: BLE001
            log.warning("#29 %s 开仓取价失败：%s", s, e)
    return open_basket(b, brk, prices, now_ms, trig), brk


def _loop() -> None:
    while not _STOP.is_set():
        try:
            now_ms = int(time.time() * 1000)
            hour_ms = now_ms // HR * HR
            opens: list = []
            brk = None
            with _LOCK:
                b = book()
                if b.get("hour") != hour_ms and now_ms - hour_ms >= 20_000:
                    opens, brk = _new_hour(b, hour_ms, now_ms)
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
            txt = log_text(opens, closes, brk)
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
    t = threading.Thread(target=_loop, name="shadow-wkndrange", daemon=True)
    _STATE["thread"], _STATE["running"] = t, True
    t.start()
    log.info("影子子账本 %s（#%d）已启动：周末区间首次突破 %.2fW → 反向 8 币，持有 %dh", SID, NO, B, HOLD_H)
    return True


def stop() -> None:
    _STOP.set()
    _STATE["running"] = False


def status() -> dict:
    b = book() if enabled() or _STATE["book"] is not None else None
    base = {"sid": SID, "no": NO, "name": NAME, "enabled": enabled(),
            "running": bool(_STATE["thread"] and _STATE["thread"].is_alive()), "last_check": _STATE["last_check"],
            "checks": _STATE["checks"], "last_error": _STATE["last_error"],
            "params": {"b": B, "brk_h": BRK_H, "hold_h": HOLD_H, "per_trade": PER_TRADE,
                       "fee_taker": FEE_TAKER, "symbols": list(SYMBOLS)}}
    if b is None:
        return base
    return {**base, "equity": equity(b), "start_equity": b["start_equity"], "positions": list(b["positions"].values()),
            "realized": b["realized"], "fees": b["fees"], "closed": len(b["trades"]) + int(b.get("trimmed_n", 0)),
            "recent_trades": b["trades"][-20:][::-1], "signals": (b.get("signals") or [])[-20:],
            "skips": (b.get("skips") or [])[-20:], "missed_downtime": (b.get("missed") or [])[-20:],
            "last_decision": b.get("last_decision")}
