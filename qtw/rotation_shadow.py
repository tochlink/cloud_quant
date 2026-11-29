"""影子子账本 #28 idio_pump_rotation_1h：单币特质急涨（币 − 其余 7 币 4h 收益的 z ≥ 6）→ 做多其余 7 币等权篮子，持有 48h（只记录，纸面）。

* 研究：docs/idio_crash_contagion_spillover_event_1h.md，output/research_idio_crash_contagion_spillover_event_1h.csv。
  预注册先验（单币特质暴跌 → 其余币跟跌「传染」做空）3/8、回退 0/8 → 否决；同族非先验镜像 L4_k6_up_follow_H48（单币特质急涨 →
  资金轮动做多其余币）8/8：OKX d8 deep +118.6 bps（t 2.63）/ test +218.9（t 2.15）/ post +51.9，未调参 new8 +97.3 / +117.2 / +48.4，
  Gate post +53.9，压力费 post 两所仍为正，邻域 k5–7 / L2 / H36–72 基本全正，随机时点安慰剂 deep/test 97–99 分位；
  但 post 只靠 2026-08-19 一笔（去掉后为负）、post 月份 3/9、post 随机分位 76–82 → 弱观察，只做纸面影子前向检验，不进默认、不碰实盘。
* 默认关闭；只有进程环境变量 QTW_SHADOW_ROTATION=1 时才启动线程（本机只在 8788 paper-default 打开）。
  测试 / 安全模式（QTW_FORBID_LIVE=1）下永不启动、不访问网络。
* 不碰默认 1000U 账本、不下任何真实 / 交易所模拟单、不经过实盘闸门。
* 信号（与 scratch/contagion1h/run.py 同口径，OKX 官方 1h 永续已收盘 K 线，默认 8 币）：r_j = ln(C_t / C_{t−4})；
  e_j = r_j − mean_{k≠j} r_k；σ_j = e_j 在 t−168…t−1 的样本标准差（≥120）；z_j = e_j / σ_j。
  max_j z_j ≥ 6 且无持仓 → 下一根开盘（整点后按 OKX 官方实时价）做多其余 7 币，持有 48h 后吃单平仓；持仓期间不再触发。
* 仓位：每币名义 0.125 × 当前权益（7 币合计 0.875×）。费用 taker 5.1 bps 每边；资金费不计（回测含资金费）。
* 停机：触发那根收盘后超过 1 根才恢复 → 不晚补开，只记 missed_downtime；到期持仓重启后按第一笔可用价补平。
数据存 SQLite 表 shadow_books（sid = idio_pump_rotation_1h，data/，不入库）。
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

SID = "idio_pump_rotation_1h"
NO = 28
NAME = "单币特质急涨 → 做多其余币轮动篮子（短线 1h，影子·弱观察）"
START_EQ = 1000.0
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "AVAXUSDT")
L = 4
SIG_W = 168
SIG_MIN = 120
K = 6.0
HOLD_H = 48
PER_TRADE = 0.125
FEE_TAKER = 0.00051
CHECK_SEC = 30
HR = 3_600_000
NEED = SIG_W + L + 2
OPEN_HEADERS = ["币种", "方向", "金额(U)", "开仓价"]
CLOSE_HEADERS = ["币种", "方向", "开仓价", "平仓价", "盈亏(U)"]

_LOCK = threading.RLock()
_STATE: dict = {"book": None, "thread": None, "running": False, "last_check": None, "last_error": "", "checks": 0, "cache": {}}
_STOP = threading.Event()


def _iso_ms(ms: int) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- 纯函数（可离线测试）
def _idio(cl: list[list[float]], i: int) -> list[float | None]:
    """cl[j] = 第 j 币对齐的收盘序列；返回第 i 根的 e_j（币 − 其余币 L 根对数收益），缺数据为 None。"""
    n = len(cl)
    r = []
    for j in range(n):
        a, b = cl[j][i], cl[j][i - L] if i - L >= 0 else None
        r.append(math.log(a / b) if a and b and a > 0 and b > 0 else None)
    out: list[float | None] = []
    for j in range(n):
        rest = [r[k] for k in range(n) if k != j and r[k] is not None]
        out.append(r[j] - sum(rest) / len(rest) if r[j] is not None and len(rest) >= 5 else None)
    return out


def zscores(cl: list[list[float]], end: int | None = None) -> list[float | None]:
    """第 end 根（默认最后一根）各币 z_j；σ 用 end−168…end−1 的 e_j（≥120 个有效）。"""
    n_bar = len(cl[0])
    i = n_bar - 1 if end is None else end
    if i - SIG_W - L < 0:
        return [None] * len(cl)
    hist = [_idio(cl, k) for k in range(i - SIG_W, i)]
    cur = _idio(cl, i)
    out: list[float | None] = []
    for j in range(len(cl)):
        xs = [h[j] for h in hist if h[j] is not None]
        if cur[j] is None or len(xs) < SIG_MIN:
            out.append(None)
            continue
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        out.append(cur[j] / sd if sd > 0 else None)
    return out


def trigger(cl: list[list[float]], end: int | None = None) -> tuple[int, float] | None:
    """返回 (急涨币下标, z) 或 None；多币同时触发取 z 最大者（只看上行）。"""
    z = zscores(cl, end)
    best = None
    for j, v in enumerate(z):
        if v is not None and v >= K and (best is None or v > best[1]):
            best = (j, v)
    return best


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


def open_basket(b: dict, shock: str, prices: dict, now_ms: int, trig_open_ms: int, z: float) -> list[list]:
    """做多除 shock 外的币（prices: symbol → 实时价）；已有任何持仓则不开。"""
    if b["positions"]:
        return []
    eq = equity(b)
    per = PER_TRADE * eq
    if per <= 1.0:
        return []
    rows = []
    entry_open = int(trig_open_ms) + HR
    for s in SYMBOLS:
        if s == shock:
            continue
        px = prices.get(s)
        if not px or not px > 0:
            continue
        fee = per * FEE_TAKER
        b["realized"] -= fee
        b["fees"] += fee
        b["positions"][s] = {"symbol": s, "side": "long", "market": "perp", "qty": per / px, "entry": float(px), "stop": None,
                             "notional": per, "fee_in": fee, "entry_time": _iso_ms(now_ms), "venue": "okx", "strategy": SID,
                             "signal_bar": _iso_ms(trig_open_ms), "shock_coin": shock, "z": round(float(z), 3),
                             "exit_due_ms": entry_open + HOLD_H * HR}
        b["marks"][s] = {"px": float(px), "t": _iso_ms(now_ms)}
        rows.append([s, "开多·永续", f"{per:.1f}", f"{px:.6g}"])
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
            log.warning("#28 %s 平仓取价失败，下次再试：%s", s, e)
            continue
        if not px > 0:
            continue
        b["positions"].pop(s)
        od = DT.overdue_info(int(p["exit_due_ms"]), now_ms, HR)
        late = od is not None and od["overdue_bars"] >= 1
        fee = abs(p["qty"] * px) * FEE_TAKER
        g = p["qty"] * (px - p["entry"])
        b["realized"] += g - fee
        b["fees"] += fee
        pnl = g - fee - p["fee_in"]
        b["marks"].pop(s, None)
        reason = f"持有期满 {HOLD_H}h" + (f"（到期 {_iso_ms(p['exit_due_ms'])}，晚 {od['overdue_bars']} 根离场）" if late else "")
        b["trades"].append({**p, "exit_time": _iso_ms(now_ms), "exit_price": px, "exit_reason": reason, "fee_out": fee,
                            "pnl_usdt": pnl, "return_pct": pnl / p["notional"] if p["notional"] else 0.0, "status": "closed"})
        rows.append([s, "平多·永续", f"{p['entry']:.6g}", f"{px:.6g}", f"{pnl:+.2f}"])
    return rows


def log_text(opens: list[list], closes: list[list], shock: str | None = None) -> str:
    tag = f"影子子账本 {SID}（#{NO}，不计入主账本）"
    parts = []
    if closes:
        parts.append(LT.block(f"{tag} 平仓", CLOSE_HEADERS, closes))
    if opens:
        parts.append(LT.block(f"{tag} 开仓" + (f"（{shock} 特质急涨）" if shock else ""), OPEN_HEADERS, opens))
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


def aligned(series: dict[str, dict], last_ts: int, n: int) -> list[list[float]]:
    ts = [last_ts - (n - 1 - k) * HR for k in range(n)]
    return [[series[s].get(t) for t in ts] for s in SYMBOLS]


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
    return os.environ.get("QTW_SHADOW_ROTATION") == "1" and os.environ.get("QTW_FORBID_LIVE") != "1"


def _new_hour(b: dict, hour_ms: int, now_ms: int) -> tuple[list[list], str | None]:
    trig = hour_ms - HR
    ser = {}
    for s in SYMBOLS:
        try:
            ser[s] = candles_live(s)
        except Exception as e:  # noqa: BLE001
            log.warning("#28 %s 取 1h K 线失败：%s", s, e)
            ser[s] = {}
    b["hour"] = int(hour_ms)
    if sum(1 for s in SYMBOLS if trig in ser[s]) < 6:
        b.setdefault("skips", []).append({"reason": "上一小时已收盘 K 线不足 6 币", "at": _iso_ms(now_ms)})
        return [], None
    cl = aligned(ser, trig, NEED)
    hit = trigger(cl)
    if hit is None:
        return [], None
    j, z = hit
    shock = SYMBOLS[j]
    b.setdefault("signals", []).append({"shock_coin": shock, "trigger": _iso_ms(trig), "z": round(z, 3), "at": _iso_ms(now_ms)})
    if b["positions"]:
        return [], None
    if DT.entry_stale(trig, now_ms, HR):
        DT.record_missed(b, {"symbol": shock, "trigger": _iso_ms(trig), "z": round(z, 3), "logged_at": _iso_ms(now_ms)})
        return [], None
    prices = {}
    for s in SYMBOLS:
        if s == shock:
            continue
        try:
            prices[s] = price_live("okx", s)
        except Exception as e:  # noqa: BLE001
            log.warning("#28 %s 开仓取价失败：%s", s, e)
    return open_basket(b, shock, prices, now_ms, trig, z), shock


def _loop() -> None:
    while not _STOP.is_set():
        try:
            now_ms = int(time.time() * 1000)
            hour_ms = now_ms // HR * HR
            opens: list = []
            shock = None
            with _LOCK:
                b = book()
                if b.get("hour") != hour_ms and now_ms - hour_ms >= 20_000:
                    opens, shock = _new_hour(b, hour_ms, now_ms)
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
            txt = log_text(opens, closes, shock)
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
    t = threading.Thread(target=_loop, name="shadow-rotation", daemon=True)
    _STATE["thread"], _STATE["running"] = t, True
    t.start()
    log.info("影子子账本 %s（#%d）已启动：单币特质急涨 L%d z≥%.0f → 做多其余币，持有 %dh", SID, NO, L, K, HOLD_H)
    return True


def stop() -> None:
    _STOP.set()
    _STATE["running"] = False


def status() -> dict:
    b = book() if enabled() or _STATE["book"] is not None else None
    base = {"sid": SID, "no": NO, "name": NAME, "enabled": enabled(),
            "running": bool(_STATE["thread"] and _STATE["thread"].is_alive()), "last_check": _STATE["last_check"],
            "checks": _STATE["checks"], "last_error": _STATE["last_error"],
            "params": {"L": L, "sig_w": SIG_W, "k": K, "hold_h": HOLD_H, "per_trade": PER_TRADE,
                       "fee_taker": FEE_TAKER, "symbols": list(SYMBOLS)}}
    if b is None:
        return base
    return {**base, "equity": equity(b), "start_equity": b["start_equity"], "positions": list(b["positions"].values()),
            "realized": b["realized"], "fees": b["fees"], "closed": len(b["trades"]) + int(b.get("trimmed_n", 0)),
            "recent_trades": b["trades"][-20:][::-1], "signals": (b.get("signals") or [])[-20:],
            "skips": (b.get("skips") or [])[-20:], "missed_downtime": (b.get("missed") or [])[-20:],
            "last_decision": b.get("last_decision")}
