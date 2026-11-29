"""影子子账本 #25 stinkbid_maker_long_1h：深度挂单接针（resting deep maker limit / stink bid）做多，持有 12 小时（只记录，纸面）。

* 研究：docs/stinkbid_maker_limit_event_1h.md（预注册 prior long_k6_H12_w168，观察 → 前向检验）。
* 默认关闭（可选策略）；只有进程环境变量 QTW_SHADOW_STINKBID=1 时才启动线程（本机只在 8788 paper-default 打开）。
  测试 / 安全模式（QTW_FORBID_LIVE=1）下永不启动、不访问网络。
* 不碰默认 1000U 账本（engine._BOOK）、不下任何真实 / 交易所模拟单、不经过实盘闸门。
* 规则（与研究脚本 scratch/stinkbid1h/run.py 同口径）：每个 UTC 整点，按 OKX 官方 1h 永续 K 线（已收盘）
  σ = 最近 W=168 根 1h 对数收益标准差，限价 lim = 上一根收盘 × exp(−K·σ)，K = 6，只挂多单（默认 8 币）。
  本小时内官方实时价 ≤ lim × (1 − 0.1%)（穿价 10 bps 才算成交）→ 按 lim 成交（maker 2 bps）；
  整点后再用刚收盘的官方 1h K 线最低价核对一次（轮询漏掉的短插针按 lim 补记，与回测同口径）。
  持有到「成交那根 1h 开盘 + 12h」后按官方实时价吃单平仓（taker 5.1 bps）；同币持仓期间不再挂单；资金费不计。
* 仓位：每笔名义 0.1 × 当前权益，本账总名义 ≤ 1.0 × 权益。
数据存 SQLite 表 shadow_books（sid = stinkbid_maker_long_1h，data/，不入库）。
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

SID = "stinkbid_maker_long_1h"
NO = 25
NAME = "深度挂单接针做多（maker 限价 6σ，持有 12h，短线 1h，影子）"
START_EQ = 1000.0
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "AVAXUSDT")
K = 6.0
W = 168
HOLD_H = 12
PEN = 0.001
PER_FILL = 0.10
MAX_GROSS = 1.0
FEE_MAKER = 0.0002
FEE_TAKER = 0.00051
CHECK_SEC = 15
HR = 3_600_000
OPEN_HEADERS = ["币种", "方向", "金额(U)", "开仓价"]
CLOSE_HEADERS = ["币种", "方向", "开仓价", "平仓价", "盈亏(U)"]

_LOCK = threading.RLock()
_STATE: dict = {"book": None, "thread": None, "running": False, "last_check": None, "last_error": "", "checks": 0}
_STOP = threading.Event()


def _iso_ms(ms: int) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- 纯函数（可离线测试）
def limit_price(closes: list[float], k: float = K, w: int = W) -> float | None:
    """closes = 按时间升序的已收盘 1h 收盘价（最后一个 = 上一根收盘）。返回 lim 或 None（历史不足）。
    σ 与研究同口径：最近 w 个对数收益（含上一根）的样本标准差（ddof=1），至少 0.9w 个。"""
    cs = [float(c) for c in closes if c and float(c) > 0]
    if len(cs) < 2:
        return None
    rs = [math.log(cs[i] / cs[i - 1]) for i in range(1, len(cs))][-w:]
    if len(rs) < int(w * 0.9):
        return None
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((r - m) ** 2 for r in rs) / (len(rs) - 1))
    return cs[-1] * math.exp(-k * sd)


def new_book() -> dict:
    return {"sid": SID, "start_equity": START_EQ, "realized": START_EQ, "positions": {}, "blocked": {}, "trades": [],
            "fees": 0.0, "created_at": iso(utcnow()), "last_decision": None, "venue": "okx", "marks": {},
            "arm": {}, "hour": None, "events": [], "skips": []}


def equity(b: dict) -> float:
    u = 0.0
    for s, p in b["positions"].items():
        m = float((b["marks"].get(s) or {}).get("px", p["entry"]))
        u += (1 if p["side"] == "long" else -1) * p["qty"] * (m - p["entry"])
    return b["realized"] + u


def arm(b: dict, hour_ms: int, closes_by_sym: dict) -> list[str]:
    """新的一小时：为每个无持仓的币挂新限价。closes_by_sym[sym] = 截至上一根（hour_ms − 1h 开盘那根）的已收盘收盘价列表。"""
    b["hour"] = int(hour_ms)
    b["arm"] = {}
    armed = []
    for s, cs in closes_by_sym.items():
        if s in b["positions"]:
            continue
        lim = limit_price(cs)
        if lim:
            b["arm"][s] = {"lim": lim, "hour": int(hour_ms), "prev_close": float(cs[-1])}
            armed.append(s)
    return armed


def try_fill(b: dict, s: str, touch_px: float, now_ms: int, src: str) -> list | None:
    """touch_px = 实时价（或已收盘 K 线最低价）。穿过 lim×(1−PEN) 才按 lim 成交（maker）。返回开仓表格行或 None。"""
    a = b["arm"].get(s)
    if not a or s in b["positions"] or not touch_px or float(touch_px) > a["lim"] * (1 - PEN):
        return None
    eq = equity(b)
    gross = sum(p["notional"] for p in b["positions"].values())
    per = min(PER_FILL * eq, max(0.0, MAX_GROSS * eq - gross))
    if per <= 1.0:
        b.setdefault("skips", []).append({"symbol": s, "reason": "总敞口已满", "at": _iso_ms(now_ms)})
        b["arm"].pop(s, None)
        return None
    px = float(a["lim"])
    f = per * FEE_MAKER
    b["realized"] -= f
    b["fees"] += f
    b["positions"][s] = {"symbol": s, "side": "long", "market": "perp", "qty": per / px, "entry": px, "stop": None,
                         "notional": per, "fee_in": f, "entry_time": _iso_ms(now_ms), "entry_src": src, "venue": "okx",
                         "strategy": SID, "signal_bar": _iso_ms(a["hour"]), "late_bars": 0, "touch_px": float(touch_px),
                         "prev_close": a["prev_close"], "exit_due_ms": int(a["hour"]) + HOLD_H * HR}
    b["marks"][s] = {"px": float(touch_px), "t": _iso_ms(now_ms)}
    b["arm"].pop(s, None)
    b.setdefault("events", []).append({"symbol": s, "lim": px, "touch": float(touch_px), "hour": _iso_ms(a["hour"]),
                                       "src": src, "at": _iso_ms(now_ms)})
    return [s, "开多·永续", f"{per:.1f}", f"{px:.6g}"]


def step_exits(b: dict, now_ms: int, price) -> list[list]:
    rows = []
    for s in list(b["positions"]):
        p = b["positions"][s]
        if now_ms < int(p["exit_due_ms"]):
            continue
        try:
            px = float(price(p["venue"], s))
        except Exception as e:  # noqa: BLE001
            log.warning("#25 %s 平仓取价失败，下次再试：%s", s, e)
            continue
        if not px > 0:
            continue
        b["positions"].pop(s)
        od = DT.overdue_info(int(p["exit_due_ms"]), now_ms, HR)
        late = od is not None and od["overdue_bars"] >= 1  # 停机期间已到期：重启后第一笔可用价补平，记计划 vs 实际
        f = abs(p["qty"] * px) * FEE_TAKER
        g = p["qty"] * (px - p["entry"])
        b["realized"] += g - f
        b["fees"] += f
        pnl = g - f - p["fee_in"]
        b["marks"].pop(s, None)
        reason = f"持有期满 {HOLD_H}h" + (f"（到期 {_iso_ms(p['exit_due_ms'])}，晚 {od['overdue_bars']} 根离场）" if late else "")
        b["trades"].append({**p, "exit_time": _iso_ms(now_ms), "exit_price": px, "exit_reason": reason,
                            "exit_src": "okx_public/mark", "fee_out": f, "pnl_usdt": pnl,
                            "return_pct": pnl / p["notional"] if p["notional"] else 0.0, "status": "closed",
                            **({"overdue_exit": True, "scheduled_exit": _iso_ms(p["exit_due_ms"]),
                                "overdue_bars": od["overdue_bars"]} if late else {})})
        rows.append([s, "平多·永续", f"{p['entry']:.6g}", f"{px:.6g}", f"{pnl:+.2f}"])
    return rows


def scan_missed(cs: list[list], hours: list[int], busy_until: int = 0) -> list[dict]:
    """停机缺口补扫（纯函数）：cs = 官方 1h K 线 [ts, o, h, l, c] 升序；hours = 停机期间本该挂单的小时开盘时刻。
    对每个小时按与实盘同口径的 lim（截至上一根收盘）检查该小时最低价是否穿价成交；会成交的只返回记录（missed_downtime），
    绝不补记成交。命中后同币 HOLD_H 小时内视为持仓中不再挂单（与回测一致）；busy_until = 重启前已有持仓的到期时刻。"""
    out = []
    by = {int(r[0]): r for r in cs}
    for h in sorted(hours):
        if h < busy_until:
            continue
        bar = by.get(int(h))
        upto = [r[4] for r in cs if r[0] < h]
        if bar is None or not upto or by.get(int(h) - HR) is None:
            continue
        lim = limit_price(upto)
        if lim and float(bar[3]) <= lim * (1 - PEN):
            out.append({"trigger": _iso_ms(int(h)), "lim": float(lim), "low": float(bar[3]), "src": "okx_official_1h_low"})
            busy_until = int(h) + HOLD_H * HR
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


def candles_live(sym: str) -> list[list]:
    """OKX 官方 1h 永续 K 线（升序），只保留已收盘（confirm=1）。行 = [ts_ms, o, h, l, c]。"""
    inst = sym.replace("USDT", "-USDT-SWAP")
    d = _get(f"https://www.okx.com/api/v5/market/candles?instId={inst}&bar=1H&limit=300")
    rows = [[int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])] for r in (d.get("data") or []) if str(r[8]) == "1"]
    return sorted(rows)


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
    for k, n in (("events", 200), ("skips", 200), ("trades", 400)):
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
    return os.environ.get("QTW_SHADOW_STINKBID") == "1" and os.environ.get("QTW_FORBID_LIVE") != "1"


def _ms_of(s: str) -> int:
    from datetime import datetime, timezone
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def _new_hour(b: dict, hour_ms: int, now_ms: int | None = None) -> list[list]:
    """整点：先用刚收盘的官方 1h K 线最低价核对上一小时未成交的挂单，再挂本小时新单。"""
    opens = []
    closes_by = {}
    for s in SYMBOLS:
        try:
            cs = candles_live(s)
        except Exception as e:  # noqa: BLE001
            log.warning("#25 %s 取 1h K 线失败：%s", s, e)
            continue
        prev = b.get("hour")
        a = b["arm"].get(s)
        now_ms = int(time.time() * 1000) if now_ms is None else now_ms
        stale = prev is not None and DT.entry_stale(int(prev), now_ms, HR)
        if a and prev is not None and not stale:
            bar = next((r for r in cs if r[0] == int(prev)), None)
            if bar is not None:
                r = try_fill(b, s, bar[3], int(prev) + HR - 1, "okx_official_1h_low")
                if r:
                    opens.append(r)
        if prev is not None and int(hour_ms) - int(prev) > HR:
            # 停机缺口：上一根挂单已过宽限（stale）+ 缺口里本该挂单的小时，按官方 K 线补扫，只记 missed_downtime
            gap = ([int(prev)] if stale and a else []) + list(range(int(prev) + HR, int(hour_ms), HR))
            p = b["positions"].get(s)
            for m in scan_missed(cs, gap, int(p["exit_due_ms"]) if p else 0):
                if DT.record_missed(b, {"symbol": s, **m, "logged_at": _iso_ms(now_ms),
                                        "late_bars": int(DT.late_bars(_ms_of(m["trigger"]) + HR, now_ms, HR))}):
                    log.info("影子子账本 %s（#%d）停机错过：%s 触发小时 %s UTC lim %.6g 最低 %.6g（missed_downtime，不补记成交）",
                             SID, NO, s, m["trigger"], m["lim"], m["low"])
        upto = [r[4] for r in cs if r[0] < hour_ms]
        if upto and cs and cs[-1][0] == hour_ms - HR:
            closes_by[s] = upto
    arm(b, hour_ms, closes_by)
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
                    opens += _new_hour(b, hour_ms)
                for s in list(b["arm"]):
                    try:
                        px = price_live("okx", s)
                    except Exception:  # noqa: BLE001
                        continue
                    r = try_fill(b, s, px, now_ms, "okx_public/mark")
                    if r:
                        opens.append(r)
                closes = step_exits(b, now_ms, price_live)
                for s, p in b["positions"].items():
                    try:
                        b["marks"][s] = {"px": price_live(p["venue"], s), "t": iso(utcnow())}
                    except Exception:  # noqa: BLE001
                        pass
                b["last_decision"] = {"at": iso(utcnow()), "armed": len(b["arm"]), "positions": len(b["positions"])}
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
    t = threading.Thread(target=_loop, name="shadow-stinkbid", daemon=True)
    _STATE["thread"], _STATE["running"] = t, True
    t.start()
    log.info("影子子账本 %s（#%d）已启动：每小时按 OKX 官方 1h K 线挂 %.0fσ 深度限价多单（%d 币），成交后持有 %dh",
             SID, NO, K, len(SYMBOLS), HOLD_H)
    return True


def stop() -> None:
    _STOP.set()
    _STATE["running"] = False


def status() -> dict:
    b = book() if enabled() or _STATE["book"] is not None else None
    base = {"sid": SID, "no": NO, "name": NAME, "enabled": enabled(),
            "running": bool(_STATE["thread"] and _STATE["thread"].is_alive()), "last_check": _STATE["last_check"],
            "checks": _STATE["checks"], "last_error": _STATE["last_error"],
            "params": {"k": K, "w": W, "hold_h": HOLD_H, "pen": PEN, "per_fill": PER_FILL, "max_gross": MAX_GROSS,
                       "fee_maker": FEE_MAKER, "fee_taker": FEE_TAKER, "symbols": list(SYMBOLS)}}
    if b is None:
        return base
    return {**base, "equity": equity(b), "start_equity": b["start_equity"], "positions": list(b["positions"].values()),
            "armed": b.get("arm", {}), "closed": len(b["trades"]) + int(b.get("trimmed_n", 0)),
            "recent_trades": b["trades"][-20:][::-1], "events": b.get("events", [])[-20:], "skips": b.get("skips", [])[-20:],
            "missed_downtime": b.get("missed", [])[-20:]}
