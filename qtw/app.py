"""FastAPI 服务：REST API + 静态单页前端。只监听 127.0.0.1。"""
from __future__ import annotations

import csv
import logging
import math
import mimetypes
import threading
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from typing import Any

import pandas as pd
from fastapi import Body, FastAPI, HTTPException
import asyncio
import json

from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

# Windows can map .js to text/plain via the registry; browsers then refuse to run
# ES modules (the 全景 page is <script type="module">). Pin the standard types.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")

from . import logtable as LT
from . import __version__, db, engine, realtime, stream, vault, worker
from . import settings as S
from .backtest import btc_spot_for_regime, run_backtest
from . import equity_series
from .live import guard
from .logsafe import setup_logging
from .market import MarketDataError
from .market import cache as mcache
from .paths import OUTPUT_DIR, STATIC_DIR, ensure_dirs
from .strategy import indicators
from .timeutil import iso, la, sh, utcnow

setup_logging()
log = logging.getLogger("qtw")
ensure_dirs()
_bt_lock = threading.Lock()
_last_bt: dict[str, Any] = {}
_persist_thread: threading.Thread | None = None
_persist_stop = threading.Event()
_persist_ticks = 0  # for periodic WAL TRUNCATE / candle+ledger prune
# 15s tick → 20 ≈ 5 min TRUNCATE; 40 ≈ 10 min prune (24/7 disk hygiene)
_WAL_TRUNCATE_EVERY = 20
_PRUNE_EVERY = 40


def clean(o):
    """NaN/Inf → None，numpy → python，保证 JSON 可序列化。"""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            o = o.item()
        except Exception:  # noqa: BLE001
            pass
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    return o


def ok(data) -> JSONResponse:
    return JSONResponse(clean(data))


def _persist_tick() -> None:
    """One mark-flush + intrabar stop poll + WAL / storage maintenance."""
    global _persist_ticks
    try:
        engine.persist_marks()
    except Exception:  # noqa: BLE001
        log.exception("persist marks failed")
    try:
        # 止损 / 止盈由 realtime.on_tick 在每个 WS tick 判定；这里只在 WS 断线（报价陈旧）时用 REST 兜底
        if not realtime.ws_fresh(S.load()["venue"]):
            ev = engine.poll_stops()
            if ev:
                log.info("%s", LT.events_block("主账本 REST 兜底止损", ev))
    except Exception:  # noqa: BLE001
        log.exception("poll stops failed")
    _persist_ticks += 1
    do_trunc = (_persist_ticks % _WAL_TRUNCATE_EVERY) == 0
    do_prune = (_persist_ticks % _PRUNE_EVERY) == 0
    try:
        # PASSIVE every tick; TRUNCATE every ~5 min so the -wal file actually shrinks
        # (PASSIVE alone left a multi-MB empty WAL after candle bulk writes).
        # Candle/ledger prune every ~10 min keeps 24/7 SQLite bounded.
        info = db.maintain_storage(truncate_wal=do_trunc, prune=do_prune)
        if do_prune and (info.get("candles_deleted") or info.get("ledger_deleted")):
            log.info(
                "storage prune: candles -%s · ledger -%s · wal=%sB",
                info.get("candles_deleted", 0),
                info.get("ledger_deleted", 0),
                info.get("wal_bytes", 0),
            )
    except Exception:  # noqa: BLE001
        log.debug("storage maintain skipped", exc_info=True)


def _mark_persister():
    # wait() returns True when stop is set (including mid-wait), so shutdown is
    # interruptible. After exit, flush dirty marks once more so a restart mid-tick
    # does not lose the last WS marks already applied in memory.
    while not _persist_stop.wait(15):
        _persist_tick()
    try:
        engine.persist_marks()
    except Exception:  # noqa: BLE001
        log.exception("final persist marks failed")


def _start_persist():
    global _persist_thread
    if _persist_thread and _persist_thread.is_alive():
        return
    _persist_stop.clear()
    _persist_thread = threading.Thread(target=_mark_persister, name="qtw-mark-persist", daemon=True)
    _persist_thread.start()


def _kick_after_freeze(gap: float) -> None:
    """机器暂停恢复后立刻跑一轮（信号 + 止损），不必等下一个 interval；自动交易关闭时什么也不做。"""
    worker.kick(f"resume after {gap:.0f}s host freeze")


def _stop_persist(timeout: float = 8.0) -> None:
    """Signal mark-persist / stop-poll to exit and join before clearing the book.

    Without a join, lifespan can null ``engine._BOOK`` while this thread is still
    inside ``poll_stops`` / ``persist_marks`` (AttributeError or lost flush).
    """
    _persist_stop.set()
    t = _persist_thread
    if t and t.is_alive():
        t.join(timeout=timeout)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup / shutdown via lifespan (replaces deprecated on_event handlers)."""
    db.connect()
    try:
        cfg = S.save(S.load())  # 确保非敏感设置落在 SQLite
    except (ValueError, KeyError, TypeError) as e:  # 旧版已保存的值不满足新加的校验时不能让服务起不来；原样加载并提示去 风控→策略参数 修正
        log.warning("已保存的设置未通过校验（原样加载，请在 风控→策略参数 修正后保存）：%s", e)
        cfg = S.load()
    bk = engine.book(cfg)
    if bk.migrated:
        log.info("已把旧版 CSV 纸面账本迁移到 SQLite：%s", bk.migrated)
    if _engine_mark not in stream._on_quote:
        stream.on_quote(_engine_mark)  # 每次按名字查 engine.mark_from_stream：engine 热加载后用新函数
    if realtime.on_tick not in stream._on_quote:
        stream.on_quote(realtime.on_tick)
    stream.on_bar_close(realtime.on_bar_close)
    from . import shadow as _shadow  # 多策略影子子账本（只记录，不碰默认账本 / 实盘）
    _shadow.load_all()
    if _shadow.on_tick not in stream._on_quote:
        stream.on_quote(_shadow.on_tick)
    stream.on_bar_close(_shadow.on_bar_close)
    from . import delist_shadow as _delist  # #15 币安下架公告做空影子（默认关；QTW_SHADOW_DELIST=1 才启动，测试模式永不启动）
    _delist.start()
    from . import unlock_shadow as _unlock  # #17 代币解锁前 72h 做空影子（默认关；QTW_SHADOW_UNLOCK=1 才启动，测试模式永不启动）
    _unlock.start()
    from . import btcwit_shadow as _btcwit  # #18 BTC 区块见证占比突发顺势影子（默认关；QTW_SHADOW_BTCWIT=1 才启动，测试模式永不启动）
    _btcwit.start()
    from . import montag_shadow as _montag  # #19 币安监控标签新增公告做空影子（默认关；QTW_SHADOW_MONTAG=1 才启动，测试模式永不启动）
    _montag.start()
    from . import levtier_shadow as _levtier  # #20 币安永续保证金档位收紧公告做空影子（默认关；QTW_SHADOW_LEVTIER=1 才启动，测试模式永不启动）
    _levtier.start()
    from . import marginadd_shadow as _marginadd  # #21 币安杠杆新增交易对公告做空影子（默认关；QTW_SHADOW_MARGINADD=1 才启动，测试模式永不启动）
    _marginadd.start()
    from . import stinkbid_shadow as _stinkbid  # #25 深度挂单接针做多影子（默认关；QTW_SHADOW_STINKBID=1 才启动，测试模式永不启动）
    _stinkbid.start()
    from . import ctaflow_shadow as _ctaflow  # #27 CTA 仓位代理快速换仓顺势影子（默认关；QTW_SHADOW_CTAFLOW=1 才启动，测试模式永不启动）
    _ctaflow.start()
    from . import rotation_shadow as _rotation  # #28 单币特质急涨 → 做多其余币轮动影子（默认关；QTW_SHADOW_ROTATION=1 才启动，测试模式永不启动）
    _rotation.start()
    from . import wkndrange_shadow as _wkndrange  # #29 周末区间首次突破 → 反向 8 币影子（默认关；QTW_SHADOW_WKNDRANGE=1 才启动，测试模式永不启动）
    _wkndrange.start()
    if _kick_after_freeze not in stream._on_host_freeze:
        stream._on_host_freeze.append(_kick_after_freeze)
    stream.start()
    _start_persist()
    # Tests set QTW_FORBID_LIVE=1 (conftest). Skip auto worker so lifespan does not
    # hold CYCLE_LOCK / open network during unrelated unit tests.
    import os as _os
    if _os.environ.get("QTW_FORBID_LIVE") != "1":
        from . import hotreload
        hotreload.start()  # 参数 / 策略代码热加载（不下单，只唤醒 worker）
    if cfg["worker"]["enabled"] and _os.environ.get("QTW_FORBID_LIVE") != "1":
        worker.start()
    elif cfg["worker"]["enabled"]:
        log.info("QTW_FORBID_LIVE=1：跳过自动启动 worker（测试/安全模式；可手动 /api/worker/start）")
    log.info("QTW %s 已启动；模式=%s；实盘闸门=%s", __version__, cfg["live"]["mode"],
             "通过" if guard.check(cfg, cfg["venue"])[0] else "关闭")
    try:
        yield
    finally:
        try:
            from . import hotreload
            hotreload.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import delist_shadow
            delist_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import unlock_shadow
            unlock_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import montag_shadow
            montag_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import levtier_shadow
            levtier_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import marginadd_shadow
            marginadd_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import btcwit_shadow
            btcwit_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import stinkbid_shadow
            stinkbid_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import ctaflow_shadow
            ctaflow_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import rotation_shadow
            rotation_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            from . import wkndrange_shadow
            wkndrange_shadow.stop()
        except Exception:  # noqa: BLE001
            pass
        worker.stop()
        _stop_persist()
        stream.stop()
        # Drop the process-wide paper-book singleton so TestClient lifespan
        # cannot leave CYCLE_LOCK / live positions poisoning later unit tests.
        with engine._BOOK_LOCK:
            engine._BOOK = None
            engine._MARK["venue"] = None
            engine._MARK["dirty"] = False
        try:
            # TRUNCATE on shutdown so the next start does not inherit a fat -wal file.
            db.checkpoint_wal("TRUNCATE")
        except Exception:  # noqa: BLE001
            try:
                db.checkpoint_wal("PASSIVE")
            except Exception:  # noqa: BLE001
                log.debug("shutdown wal checkpoint skipped", exc_info=True)
        log.info("QTW 已关闭（worker / stream / persist 已请求停止）")


app = FastAPI(title="QTW 量化交易控制台", version=__version__, lifespan=lifespan)
from .strategies_api import router as _strategies_router  # noqa: E402  多策略页（v7）
app.include_router(_strategies_router)


# ---------------- 状态 / 总览 ----------------
def _engine_mark(q) -> None:
    engine.mark_from_stream(q)


@app.get("/api/status")
def status():
    cfg = S.load()
    live_ok, reasons = guard.check(cfg, cfg["venue"])
    return ok({"version": __version__, "time": iso(utcnow()), "time_la": la(utcnow()), "time_sh": sh(utcnow()), "settings": cfg,
               "mode": "live" if S.live_armed(cfg) else "paper", "live_gate_open": live_ok,
               "live_block_reasons": reasons, "worker": worker.status(), "vault": vault.status(),
               "stream": stream.status(cfg["venue"]), "db": {"path": str(db.db_path()), "counts": db.counts()},
               "confirm_phrase_required": S.LIVE_CONFIRM_PHRASE})


@app.get("/api/health")
def health():
    """Lightweight smoke probe. No secrets, no vault, no full settings dump.

    Used by ensure_up.sh / the 10-minute polish routine. Includes venue,
    live-gate booleans, stream watchdog / rest_fill_inflight / ws_conn_max_age / early_stall_fill, persist_running, a compact paper
    snapshot, and BTC perp mark so monitors can confirm paper mode + live
    prices in one call without /api/status or inventing quotes.
    """
    cfg = S.load()
    st = stream.status(cfg["venue"])
    w = worker.status()
    live_ok, _reasons = guard.check(cfg, cfg["venue"])
    paper = None
    btc_perp = None
    try:
        bk = engine.book(cfg)
        paper = {
            "equity": round(float(bk.equity()), 4),
            "positions": len(bk.positions),
            "starting_equity": float(bk.starting),
        }
    except Exception:  # noqa: BLE001
        log.exception("health paper snapshot failed")
    try:
        snap = stream.snapshot(cfg["venue"])
        rec = (snap.get("prices") or {}).get("BTCUSDT", {}).get("perp")
        if isinstance(rec, dict) and rec.get("price") is not None:
            btc_perp = {
                "price": float(rec["price"]),
                "kind": rec.get("kind") or "mark",
                "age_sec": rec.get("age_sec"),
                "source": rec.get("source") or "",
            }
    except Exception:  # noqa: BLE001
        log.exception("health btc_perp snapshot failed")
    try:
        from . import hotreload
        _stale = hotreload.stale_modules()
    except Exception:  # noqa: BLE001
        _stale = []
    return ok({
        "ok": True,
        "mode": "live" if S.live_armed(cfg) else "paper",
        "venue": cfg["venue"],
        "live_enabled": bool(cfg.get("live", {}).get("live_enabled")),
        "live_gate_open": bool(live_ok),
        "stream": {
            "mode": st.get("mode"),
            "running": bool(st.get("running")),
            "quotes_ws_fresh": st.get("quotes_ws_fresh"),
            "quotes_rest_fresh": st.get("quotes_rest_fresh"),
            "watchdog_running": bool(st.get("watchdog_running")),
            "loop_heartbeat_age_sec": st.get("loop_heartbeat_age_sec"),
            "rest_fill_inflight": bool(st.get("rest_fill_inflight")),
            "stall_suspect_count": st.get("stall_suspect_count"),
            "host_freeze_count": st.get("host_freeze_count"),
            "last_host_freeze_gap_sec": st.get("last_host_freeze_gap_sec"),
            "ws_conn_max_age_sec": st.get("ws_conn_max_age_sec"),
            "early_stall_fill_count": st.get("early_stall_fill_count"),
            "last_early_stall_fill_age_sec": st.get("last_early_stall_fill_age_sec"),
            "last_early_stall_fill_n": st.get("last_early_stall_fill_n"),
            "last_zombie_kick_age_sec": st.get("last_zombie_kick_age_sec"),
            "last_zombie_max_age_sec": st.get("last_zombie_max_age_sec"),
        },
        "quotes_ws_fresh": st.get("quotes_ws_fresh"),
        "worker": {"running": bool(w.get("running"))},
        "persist_running": bool(_persist_thread and _persist_thread.is_alive()),
        "code_restart_needed": bool(_stale),
        "stale_modules": [m["module"] for m in _stale],
        "paper": paper,
        "btc_perp": btc_perp,
        "time": iso(utcnow()),
        "time_sh": sh(utcnow()),
    })


def _closed_trades(fills: list[dict]) -> list[dict]:
    return [f for f in fills if f["action"] == "close"]


def _nan_none(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _period_pnl(ledger: list, eq_now: float, starting: float, closed: list) -> dict:
    """总览用的分期盈亏：按北京时间自然日 / 月，用真实账本快照（该期最后一个快照 − 上一期最后一个快照）。
    当期以当前权益收尾；没有快照的日子不补点（不插值、不造数）。盈亏比 = 平均盈利 / |平均亏损|（已平仓）。"""
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    bj = _tz(_td(hours=8))
    def key(t, n):
        try:
            return _dt.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(bj).isoformat()[:n]
        except Exception:
            return None
    now_bj = utcnow().astimezone(bj)
    out = {}
    for name, n in (("daily", 10), ("monthly", 7)):
        last: dict = {}
        for r in ledger:
            k = key(r["time"], n)
            if k:
                last[k] = float(r["equity_usdt"])
        cur = now_bj.isoformat()[:n]
        last[cur] = float(eq_now)
        ks = sorted(last)
        rows, prev = [], float(starting)
        for k in ks:
            rows.append({"period": k, "pnl": last[k] - prev, "ret": (last[k] / prev - 1) if prev else None, "equity": last[k]})
            prev = last[k]
        out[name] = rows[-31:] if name == "daily" else rows[-12:]
    d = out["daily"]
    out["today"] = d[-1] if d else None
    yk = (now_bj - _td(days=1)).isoformat()[:10]
    out["yesterday"] = next((r for r in d if r["period"] == yk), None)
    m = out["monthly"]
    out["this_month"] = m[-1] if m else None
    out["last_month"] = m[-2] if len(m) > 1 else None
    pnl = [float(f["realized_pnl_usdt"]) for f in closed]
    w = [x for x in pnl if x > 0]; l = [x for x in pnl if x <= 0]
    out["payoff_ratio"] = (sum(w) / len(w)) / abs(sum(l) / len(l)) if w and l and sum(l) != 0 else None
    out["tz"] = "北京时间"
    return out


def _lev_fields(p) -> dict:
    """持仓的杠杆 / 逐仓保证金 / 强平价 / 距强平与距止损（%，按标记价）。现货仓杠杆 1、无强平价。"""
    mk = float(p.mark_price or 0)
    lq = float(getattr(p, "liq_price", 0) or 0)
    perp = p.market == "perp"
    d_liq = (abs(mk - lq) / mk) if perp and lq > 0 and mk > 0 else None
    d_stop = (abs(mk - float(p.stop_price)) / mk) if mk > 0 and p.stop_price else None
    return {"leverage": float(getattr(p, "leverage", 1) or 1) if perp else 1.0,
            "margin_usdt": float(getattr(p, "margin_usdt", 0) or 0) or abs(p.qty * p.entry_price),
            "liq_price": lq if perp and lq > 0 else None, "liq_distance_pct": d_liq, "stop_distance_pct": d_stop,
            "stop_before_liq": (d_stop is None or d_liq is None or d_stop < d_liq),
            "lev_reason": getattr(p, "lev_reason", "") or "", "funding_usdt": float(getattr(p, "funding_usdt", 0) or 0),
            "side_cn": "做多" if p.side == "long" else "做空", "market_cn": "现货" if p.market == "spot" else "USDT 永续"}


def _margin_summary(cfg: dict, bk, eq: float) -> dict:
    from . import leverage as LV
    mu = bk.margin_used()
    rk = cfg["risk"]
    return {"margin_used_usdt": mu, "free_margin_usdt": eq - mu, "margin_used_pct": (mu / eq) if eq > 0 else None,
            "funding_total_usdt": float(getattr(bk, "funding_total", 0.0) or 0.0),
            "trade_mode": rk.get("trade_mode", "perp_both"), "perp_leverage": rk.get("perp_leverage", 1),
            "leverage_scales_exposure": bool(rk.get("leverage_scales_exposure", False)), "exposure_mult": LV.exposure_mult(cfg),
            "leverage_warn": int(rk.get("perp_leverage", 1) or 1) > LV.LEV_WARN}


def _dashboard_data() -> dict:
    """Shared paper-book snapshot used by /api/dashboard and thin monitoring aliases."""
    cfg = S.load()
    bk = engine.book(cfg)
    eq = bk.equity()
    positions = [{"symbol": p.symbol, "market": p.market, "side": p.side, "qty": p.qty, "entry_price": p.entry_price,
                  "entry_time": p.entry_time, "mark_price": p.mark_price, "mark_time": p.mark_time,
                  "mark_source": p.mark_source, "venue": p.venue,
                  "stop_price": p.stop_price, "notional": p.qty * p.mark_price,
                  "weight": (p.qty * p.mark_price / eq) if eq else 0, "upnl": p.upnl(),
                  "upnl_pct": p.upnl_pct(), "halted": p.symbol in bk.halts,
                  "init_stop": engine._init_stop(p), "tp_done": bool(p.tp_done), "be_moved": bool(p.be_moved),
                  "tp_price": _nan_none(engine.partial_tp_price(p, cfg["strategy"])),
                  "tp_enabled": bool(cfg["strategy"].get("tp_partial")), "tp_r": cfg["strategy"].get("tp_partial_r", 2.0),
                  "tp_frac": cfg["strategy"].get("tp_frac", 0.5), "exit_rule_cn": engine.exit_rule_cn(p.side, cfg["strategy"]),
                  "book": "长线", "selected": p.symbol in cfg["symbols"], **_lev_fields(p)}
                 for p in bk.positions.values()]
    fills = bk.fills()
    ledger = bk.ledger()
    # 胜率 / 已平笔数 / 盈亏比按成交页同一口径：开平配对后的整笔净盈亏（含开仓费），不是只看平仓那条成交
    closed = [{"realized_pnl_usdt": float(t["pnl_usdt"] or 0), "time": t["exit_time"]}
              for t in bk.trade_records() if t.get("status") == "closed"]
    wins = [f for f in closed if float(f["realized_pnl_usdt"]) > 0]
    week_ago = (utcnow() - timedelta(days=7)).isoformat()
    week_fills = [f for f in fills if f["time"].replace("Z", "+00:00") >= week_ago]
    eqs = [float(r["equity_usdt"]) for r in ledger] or [eq]
    peak, dd = -1e18, []
    for v in eqs:
        peak = max(peak, v)
        dd.append(v / peak - 1 if peak > 0 else 0)
    week_ledger = [r for r in ledger if r["time"].replace("Z", "+00:00") >= week_ago]
    week_start_eq = float(week_ledger[0]["equity_usdt"]) if week_ledger else bk.starting
    now = utcnow()
    return {
        **_margin_summary(cfg, bk, eq),
        "time": iso(now), "time_la": la(now), "time_sh": sh(now), "mode": "live" if S.live_armed(cfg) else "paper",
        "venue": cfg["venue"], "starting_equity": bk.starting, "equity": eq, "realized": bk.realized,
        "unrealized": eq - bk.realized, "cash_free": eq - bk.margin_used(), "gross": bk.gross(), "net": bk.net(),
        "total_pnl": eq - bk.starting, "total_return": eq / bk.starting - 1,
        # realized = 起始资金 + 已实现盈亏 − 手续费（账面资本）；realized_pnl 才是净已实现
        "book_capital": bk.realized, "realized_pnl": bk.realized - bk.starting,
        "week": {"pnl": eq - week_start_eq,
                 "gains": sum(float(f["realized_pnl_usdt"]) for f in week_fills if float(f["realized_pnl_usdt"]) > 0),
                 "losses": sum(float(f["realized_pnl_usdt"]) for f in week_fills if float(f["realized_pnl_usdt"]) < 0),
                 "fills": len(week_fills)},
        "positions": positions, "recent_fills": list(reversed(fills[-40:])),
        "ledger": [{"time": r["time"], "equity": float(r["equity_usdt"]), "gross": float(r["gross_exposure_usdt"]),
                    "net": float(r["net_exposure_usdt"])} for r in ledger[-300:]],
        "drawdown": dd[-300:], "max_drawdown": min(dd) if dd else 0, "closed_trades": len(closed),
        "win_rate": (len(wins) / len(closed)) if closed else None, "worker": worker.status(),
        "pnl_by_trade": [float(f["realized_pnl_usdt"]) for f in closed[-30:]],
        "periods": _period_pnl(ledger, eq, bk.starting, closed),
        "shadow_books": _shadow_brief(),
    }


def _shadow_brief() -> list[dict]:
    """影子子账本概况（持仓页提示用；不计入上面的主账本数字）。"""
    try:
        from . import shadow
        return [{k: x[k] for k in ("sid", "book", "no", "equity", "open", "closed")} for x in shadow.summary()]
    except Exception:  # noqa: BLE001
        return []


@app.get("/api/dashboard")
def dashboard():
    return ok(_dashboard_data())


def _paper_payload() -> dict:
    """Shared paper-book fields for /api/paper and monitoring aliases."""
    d = _dashboard_data()
    return {k: d[k] for k in (
        "time", "time_la", "time_sh", "mode", "venue", "starting_equity", "equity",
        "realized", "book_capital", "realized_pnl", "unrealized", "cash_free", "gross", "net",
        "total_pnl", "total_return",
        "week", "positions", "recent_fills", "ledger", "max_drawdown", "closed_trades",
        "win_rate", "worker",
    )}


@app.get("/api/paper")
def paper():
    """Thin alias: paper-book snapshot (equity, exposure, positions, fills, ledger)."""
    return ok(_paper_payload())


@app.get("/api/paper/book")
@app.get("/api/paper/snapshot")
def paper_book_alias():
    """Monitoring aliases (/api/paper/book, /api/paper/snapshot) → same as /api/paper."""
    return ok(_paper_payload())


@app.get("/api/paper/equity")
def paper_equity():
    """Ledger equity points with fills / orders / signal_log events attached by time.

    Every equity value is a real paper_ledger snapshot or the book's current
    official equity(). No interpolated or mock mid-points are returned.
    """
    cfg = S.load()
    return ok(equity_series.for_book(engine.book(cfg)))


@app.get("/api/positions")
def positions():
    """Thin alias: current paper positions plus equity / exposure."""
    d = _dashboard_data()
    return ok({k: d[k] for k in (
        "time", "time_la", "time_sh", "mode", "venue", "equity", "gross", "net", "positions",
    )})


@app.get("/api/quotes")
def quotes():
    """Thin alias: live public quotes from the stream snapshot (no new market calls)."""
    cfg = S.load()
    st = stream.status(cfg["venue"])
    snap = stream.snapshot(cfg["venue"])
    flat = []
    for sym, mkts in sorted(snap.get("prices", {}).items()):
        for mkt, rec in mkts.items():
            row = {"symbol": sym, "market": mkt}
            row.update(rec)
            flat.append(row)
    now = utcnow()
    return ok({
        "time": iso(now), "time_la": la(now), "time_sh": sh(now),
        "venue": cfg["venue"],
        "stream_mode": st.get("mode"),
        "quotes_ws_fresh": st.get("quotes_ws_fresh"),
        "quotes_rest_fresh": st.get("quotes_rest_fresh"),
        "quotes_total": st.get("quotes_total"),
        "prices": snap.get("prices", {}),
        "quotes": flat,
    })


@app.get("/api/risk")
def risk_overview():
    """Thin alias: risk rules plus current per-name weight and gross usage."""
    cfg = S.load()
    d = _dashboard_data()
    rk = cfg["risk"]
    eq = float(d["equity"] or 0)
    gross = float(d["gross"] or 0)
    name_cap = float(rk["max_weight_per_name"])
    gross_cap = float(rk["max_gross_exposure"])
    rows = []
    breaches = []
    for p in d["positions"]:
        w = float(p["weight"] or 0)
        over = w > name_cap + 1e-12
        if over:
            breaches.append(p["symbol"])
        rows.append({
            "symbol": p["symbol"], "market": p["market"], "side": p["side"],
            "notional": p["notional"], "weight": p["weight"], "upnl": p["upnl"],
            "stop_price": p["stop_price"], "over_name_cap": over,
        })
    gross_usage = (gross / eq) if eq else 0.0
    return ok({
        "time": d["time"], "time_la": d["time_la"], "time_sh": d["time_sh"],
        "mode": d["mode"], "venue": d["venue"],
        "rules": rk,
        "starting_equity": d["starting_equity"],
        "equity": d["equity"], "gross": d["gross"], "net": d["net"],
        "gross_usage": gross_usage,
        "max_risk_per_trade": rk["max_risk_per_trade"],
        "max_weight_per_name": name_cap,
        "max_gross_exposure": gross_cap,
        "positions": rows,
        "name_cap_breaches": breaches,
        "name_cap_ok": not breaches,
        "gross_cap_ok": gross_usage <= gross_cap + 1e-9,
    })


@app.get("/api/signals")
def signals(quotes: bool = True):
    cfg = S.load()
    sig = engine.compute_signals(cfg, with_quotes=quotes)
    for r in sig.get("rows", []):
        r.setdefault("book", "长线")  # 当前信号全部来自长线 4h 核心；短线层未通过验证、关闭
    sig["short_layer"] = {"enabled": bool(cfg["short_layer"]["enabled"]), "validated": S.SHORT_LAYER_VALIDATED}
    sig["csv"] = engine.export_signals_csv(sig)
    sig["cycle"] = _signal_cycle_meta(cfg, sig)
    try:
        from . import signal_log
        sig["signal_log"] = signal_log.recent(30)
    except Exception as e:  # noqa: BLE001
        sig["signal_log"], sig["signal_log_error"] = [], str(e)[:200]
    return ok(sig)


@app.get("/api/signals/log")
def signals_log(limit: int = 50):
    from . import signal_log
    return ok({"rows": signal_log.recent(max(1, min(500, int(limit))))})


def _signal_cycle_meta(cfg: dict, sig: dict) -> dict:
    """信号重算节奏：页面显示「上次计算 / 依据的已收盘 K 线 / 下次重算（下一根收盘）」，北京时间。"""
    from . import worker
    rows = [r for r in sig.get("rows", []) if r.get("as_of")]
    bar = max((r["as_of"] for r in rows), default="")
    nxt = min((r["next_check"] for r in rows if r.get("next_check")), default="")
    to_sh = lambda t: sh(pd.Timestamp(t).to_pydatetime()) if t else ""
    ws = worker.status()
    return {"computed_at": sig.get("generated_at"), "computed_at_sh": sig.get("generated_at_sh"),
            "bar_as_of": bar, "bar_as_of_sh": to_sh(bar), "next_recompute": nxt, "next_recompute_sh": to_sh(nxt),
            "interval": cfg["strategy"]["interval"], "worker_running": ws.get("running"),
            "worker_last_run_sh": ws.get("last_run_sh"), "worker_interval_sec": cfg["worker"]["interval_sec"],
            "rebalance_band": cfg["strategy"].get("rebalance_band", 0)}


@app.get("/api/candles")
def candles(symbol: str, bars: int = 300, market: str = "spot", interval: str = ""):
    """图表 K 线：interval 可选 1m 5m 10m 15m 1h 4h 1d 1w 1M 1y（默认策略周期）。10m 由官方 1m 聚合，1w/1M/1y 由官方 1D 聚合。"""
    from .market import chart as mchart
    cfg = S.load()
    st = cfg["strategy"]
    if market not in ("spot", "perp"):
        raise HTTPException(400, "market 只能是 spot 或 perp")
    iv = interval or st["interval"]
    if iv not in mchart.CHART_INTERVALS:
        raise HTTPException(400, f"不支持的周期 {iv}")
    bars = max(st["slow_ma"] + 10, min(1000, bars))
    try:
        df = mchart.chart_candles(cfg["venue"], symbol.upper(), iv, bars, market)
    except MarketDataError as e:
        raise HTTPException(502, f"行情获取失败：{e}") from e
    if df.empty:
        raise HTTPException(502, "交易所未返回该周期的已收盘 K 线")
    ind = indicators(df.drop(columns=["partial"], errors="ignore"), st["fast_ma"], st["slow_ma"], st["atr_period"], st.get("confirm_bars", 1))
    t = ((ind["open_time"] - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)).astype(int).tolist()
    markers = []
    if iv == st["interval"]:  # 交叉标记只在策略周期上显示（信号只用 4h）
        ch = ind["signal"].ne(ind["signal"].shift(1)) & ind["sma_slow"].notna() & ind["signal"].shift(1).notna()
        markers = [{"time": int(t[i]), "signal": int(ind["signal"].iloc[i])} for i in range(len(ind)) if ch.iloc[i] and i > 0]
    part = df["partial"].tolist() if "partial" in df else [False] * len(df)
    return ok({"symbol": symbol.upper(), "venue": cfg["venue"], "interval": iv, "strategy_interval": st["interval"], "market": market,
               "data_source": df.attrs.get("data_source"), "source_host": df.attrs.get("source_host"),
               "fetched_at": df.attrs.get("fetched_at"), "aggregated_from": df.attrs.get("aggregated_from", ""),
               "interval_sec": mchart.SEC[iv], "partial_last": bool(part[-1]) if part else False,
               "candles": [{"time": int(t[i]), "open": r.open, "high": r.high, "low": r.low, "close": r.close}
                           for i, r in enumerate(ind.itertuples())],
               "fast": [{"time": int(t[i]), "value": v} for i, v in enumerate(ind["sma_fast"]) if not pd.isna(v)],
               "slow": [{"time": int(t[i]), "value": v} for i, v in enumerate(ind["sma_slow"]) if not pd.isna(v)],
               "markers": markers})


@app.get("/api/chart/yoy")
def chart_yoy(symbol: str = "ETHUSDT", interval: str = "1d", years: str = "", market: str = "spot", mode: str = "pct"):
    """同比叠加：同一币种不同年份在「一年中的同一天」横轴上对比（pct：按当年第一根收盘归一为 %；raw：原始价格）。"""
    from .market import chart as mchart
    cfg = S.load()
    if market not in ("spot", "perp") or mode not in ("pct", "raw"):
        raise HTTPException(400, "参数无效")
    ys = [int(x) for x in str(years).split(",") if x.strip().isdigit()]
    if not ys:
        now = pd.Timestamp.utcnow().year
        ys = [now - 1, now]
    try:
        return ok(mchart.yoy(cfg["venue"], symbol.upper(), interval, ys, market, mode))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except MarketDataError as e:
        raise HTTPException(502, f"行情获取失败：{e}") from e


# ---------------- 指标页（只作参考证据，不参与下单） ----------------
IND_TFS = ["1m", "5m", "10m", "1h", "4h", "1d"]
IND_WARMUP = 260  # SMA150 / 一目 52+26 等需要的预热根数


def _ind_args(symbol: str, venue: str, market: str, interval: str = "4h"):
    sym = symbol.upper().replace("/", "").replace("-", "")
    if sym not in S.SUPPORTED_SYMBOLS:
        raise HTTPException(400, f"只支持 {', '.join(S.SUPPORTED_SYMBOLS)}")
    v = (venue or S.load()["venue"]).lower()
    if v not in ("okx", "gate"):
        raise HTTPException(400, "venue 只能是 okx 或 gate")
    if market not in ("spot", "perp"):
        raise HTTPException(400, "market 只能是 spot 或 perp")
    if interval not in IND_TFS:
        raise HTTPException(400, f"周期只能是 {' / '.join(IND_TFS)}")
    return sym, v


def _ind_frame(v: str, sym: str, iv: str, bars: int, market: str) -> pd.DataFrame:
    from .market import chart as mchart
    if iv == "10m":  # 10m 由官方 1m 聚合；图表接口最多取 3000 根 1m，这里多取一些以覆盖指标预热
        from .fastlayer import aggregate
        df = aggregate(mcache.candles(v, sym, "1m", min(6000, bars * 10 + 20), market), 10, 1).tail(bars).reset_index(drop=True)
    else:
        df = mchart.chart_candles(v, sym, iv, bars, market)
    if df.empty:
        raise HTTPException(502, "交易所未返回该周期的已收盘 K 线")
    return df


def _forming_seed(v: str, sym: str, market: str, iv: str, df: pd.DataFrame) -> dict | None:
    """当前未收盘 K 线的起点：由本根开始后已收盘的官方 1m 聚合（只用于图上实时跳动，不参与任何指标 / 信号）。"""
    from .market import chart as mchart
    try:
        start = pd.Timestamp(df["close_time"].iloc[-1])
        if iv == "1m":
            return None
        m1 = mcache.candles(v, sym, "1m", min(1500, mchart.SEC[iv] // 60 + 5), market)
        x = m1[pd.to_datetime(m1["open_time"], utc=True) >= start]
        if x.empty:
            return None
        return {"time": int(start.timestamp()), "open": float(x["open"].iloc[0]), "high": float(x["high"].max()),
                "low": float(x["low"].min()), "close": float(x["close"].iloc[-1]), "n_1m": int(len(x))}
    except Exception:  # noqa: BLE001
        return None


@app.get("/api/indicators")
def indicators_page(symbol: str = "BTCUSDT", venue: str = "", market: str = "spot", interval: str = "4h", bars: int = 300):
    """指标页数据：官方已收盘 K 线 + 全部指标序列 + 每个指标的多空标签与理由 + 证据分。"""
    from . import ta
    sym, v = _ind_args(symbol, venue, market, interval)
    show = max(60, min(500, int(bars)))
    try:
        df = _ind_frame(v, sym, interval, show + IND_WARMUP, market)
    except MarketDataError as e:
        raise HTTPException(502, f"行情获取失败：{e}") from e
    raw = df.drop(columns=["partial"], errors="ignore")
    ind = ta.compute(raw, interval)
    V = ta.votes(ind)
    ind["score"] = ta.score_series(ind, V)
    tech = ta.cards(ind, V)
    tech_sum = ta.summarize(tech)
    extra = []
    try:
        h1 = _ind_frame(v, sym, "1h", 30, "perp")
        c1 = h1["close"].astype(float)
        chg = float(c1.iloc[-1] / c1.iloc[-25] - 1) if len(c1) >= 25 else None
    except Exception:  # noqa: BLE001
        chg = None
    extra += ta.deriv_cards(ta.derivatives(v, sym), chg)
    try:
        btc = mcache.candles(v, "BTCUSDT", "4h", 1300, "spot")
    except Exception:  # noqa: BLE001
        btc = None
    extra.append(ta.btc_regime_card(btc, int(S.load()["strategy"].get("btc_regime_ma") or 1200)))
    allc = tech + extra
    forming = _forming_seed(v, sym, market, interval, df)
    tail = ind.tail(show)
    t = ((tail["open_time"] - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)).astype(int).tolist()
    from .market import chart as mchart
    return ok({"symbol": sym, "venue": v, "market": market, "interval": interval, "interval_cn": ta.TF_CN[interval],
               "interval_sec": mchart.SEC[interval], "data_source": df.attrs.get("data_source"), "source_host": df.attrs.get("source_host"),
               "aggregated_from": df.attrs.get("aggregated_from", ""), "fetched_at": df.attrs.get("fetched_at"),
               "times": t, "candles": [{"time": t[i], "open": r.open, "high": r.high, "low": r.low, "close": r.close, "volume": r.volume}
                                       for i, r in enumerate(tail.itertuples())],
               "series": ta.series_payload(ind, show), "cards": allc, "forming": forming, "tech_summary": tech_sum, "summary": ta.summarize(allc),
               "note": "参考证据：只展示，不参与下单。信号只用已收盘 K 线；最后一根未收盘 K 线只在图上实时跳动。"})


@app.get("/api/indicators/matrix")
def indicators_matrix(symbol: str = "BTCUSDT", venue: str = "", market: str = "spot"):
    """多周期证据矩阵：1分钟 ~ 日线各自的技术面证据分（同一套投票规则）。"""
    from . import ta
    sym, v = _ind_args(symbol, venue, market)
    rows = []
    for iv in IND_TFS:
        try:
            df = _ind_frame(v, sym, iv, 300 if iv != "10m" else 280, market).drop(columns=["partial"], errors="ignore")
            snap = ta.tech_snapshot(df, iv)
            rows.append({"interval": iv, "interval_cn": ta.TF_CN[iv], "book": "长线" if iv in ("4h", "1d") else "短线", **snap})
        except Exception as e:  # noqa: BLE001
            rows.append({"interval": iv, "interval_cn": ta.TF_CN[iv], "book": "长线" if iv in ("4h", "1d") else "短线",
                         "error": str(getattr(e, "detail", e))[:160]})
    return ok({"symbol": sym, "venue": v, "market": market, "rows": rows, "threshold": ta.BULL_TH})


# ---------------- 纸面 / 自动交易 ----------------
@app.post("/api/cycle")
def cycle():
    try:
        return ok(engine.run_cycle(S.load(), note="手动执行"))
    except MarketDataError as e:
        raise HTTPException(502, str(e)) from e


@app.get("/api/worker/status")
def worker_status():
    """Read-only worker probe (avoid POST /api/worker/status → 405)."""
    return ok(worker.status())


@app.get("/api/realtime")
def realtime_status():
    """事件驱动状态：tick / K 线收盘事件 → 决策的延迟（本进程收到事件到判定完成）。"""
    return ok(realtime.status())


_SL_RESEARCH = None


@app.get("/api/short_layer")
def short_layer():
    global _SL_RESEARCH
    if _SL_RESEARCH is None:
        from pathlib import Path
        _SL_RESEARCH = json.loads((Path(__file__).parent / "short_layer_research.json").read_text(encoding="utf-8"))
    cfg = S.load()
    return ok({**cfg["short_layer"], "validated": S.SHORT_LAYER_VALIDATED, "research": _SL_RESEARCH,
               "locked_reason": "" if S.SHORT_LAYER_VALIDATED else "未通过验证：两家交易所未见数据上扣费后每笔期望均为负，不能开启"})


@app.get("/api/universe")
def universe():
    """开始交易时的币种选择：支持的币种、上次选择、取消勾选后仍持仓的币。"""
    cfg = S.load()
    held = {s: {"side": p.side, "market": p.market, "qty": p.qty} for s, p in engine.book(cfg).positions.items()}
    sup = list(dict.fromkeys(S.SUPPORTED_SYMBOLS + list(cfg["symbols"]) + list(held)))
    return ok({"supported": sup, "selected": cfg["symbols"], "held": held,
               "deselect_policy": cfg["worker"].get("deselect_policy", "keep")})


def _apply_selection(body: dict) -> dict:
    """保存币种选择；policy=flatten 时把取消勾选、仍有纸面持仓的币按官方价平掉。返回 {symbols, flattened, kept}。"""
    cfg = S.load()
    syms = [str(x).upper() for x in (body.get("symbols") or []) if str(x).strip()]
    allowed = set(S.SUPPORTED_SYMBOLS) | set(cfg["symbols"])
    bad = [x for x in syms if x not in allowed]
    if bad:
        raise HTTPException(400, f"不支持的币种：{'、'.join(bad)}")
    if not syms:
        raise HTTPException(400, "请至少选择一个币种")
    policy = body.get("deselect_policy", cfg["worker"].get("deselect_policy", "keep"))
    if policy not in ("keep", "flatten"):
        raise HTTPException(400, "deselect_policy 只能是 keep 或 flatten")
    S.update({"symbols": syms, "worker": {"deselect_policy": policy}})
    realtime.invalidate_cfg()
    flattened, kept = [], []
    for s in list(engine.book(cfg).positions):
        if s in syms:
            continue
        if policy == "flatten":
            out = engine.close_position(s)
            (flattened if out.get("ok") else kept).append(s)
        else:
            kept.append(s)
    return {"symbols": syms, "flattened": flattened, "kept": kept, "deselect_policy": policy}


@app.post("/api/worker/{action}")
def worker_ctl(action: str, body: dict | None = Body(default=None)):
    if action == "start":
        sel = _apply_selection(body) if body and body.get("symbols") is not None else None
        S.update({"worker": {"enabled": True}})
        worker.start()
        if sel is not None:
            return ok({**worker.status(), "selection": sel})
    elif action == "stop":
        S.update({"worker": {"enabled": False}})
        worker.stop()
    elif action == "status":
        # Allow POST /api/worker/status for clients that only speak POST.
        return ok(worker.status())
    else:
        raise HTTPException(404)
    return ok(worker.status())


@app.post("/api/kill")
def kill():
    return ok(engine.kill_switch())


@app.post("/api/paper/flatten")
def paper_flatten():
    """一键清仓：按官方价平掉全部纸面持仓。实盘仅在闸门全开时发减仓单；默认纸面、不关闭自动交易。"""
    return ok(engine.flatten_all())


@app.post("/api/positions/{symbol}/close")
def position_close(symbol: str):
    out = engine.close_position(symbol)
    if not out.get("ok"):
        err = out.get("error") or "平仓失败"
        code = 404 if "无" in err and "持仓" in err else 409
        raise HTTPException(code, err)
    return ok(out)


@app.post("/api/positions/{symbol}/halt")
def position_halt(symbol: str):
    return ok(engine.set_halt(symbol, True))


@app.post("/api/positions/{symbol}/resume")
def position_resume(symbol: str):
    return ok(engine.set_halt(symbol, False))


@app.post("/api/paper/reset")
def paper_reset():
    cfg = S.load()
    if worker.status()["running"]:
        raise HTTPException(409, "请先停止自动交易")
    engine.book(cfg).reset(cfg["risk"]["starting_equity_usdt"])
    engine.export_paper_csv(cfg)
    return ok({"reset": True})


@app.get("/api/fills")
def fills():
    return ok(list(reversed(engine.book().fills())))


@app.get("/api/orders")
def orders():
    return ok(engine.book().orders(300))


@app.get("/api/trades")
def trades():
    """Round-trip paper trade records (entry/exit paired). Newest first."""
    return ok([{**t, "book": t.get("book") or "长线"} for t in reversed(engine.book().trade_records())])


@app.get("/api/trades/summary")
def trades_summary():
    """成交页对账条：主账本（成交记录盈亏 + 资金费 = 权益变化）与各影子子账本（独立 1000U，不计入主账本）。"""
    from . import shadow
    bk = engine.book()
    return ok({"main": bk.reconcile(), "shadow": shadow.summary()})


@app.get("/api/shadow/delist")
def shadow_delist():
    """#15 币安官方下架公告做空影子子账本状态（纸面，不计入主账本）。"""
    from . import delist_shadow
    return ok(delist_shadow.status())


@app.get("/api/shadow/montag")
def shadow_montag():
    """#19 币安官方监控标签新增公告做空影子子账本状态（纸面，不计入主账本）。"""
    from . import montag_shadow
    return ok(montag_shadow.status())


@app.get("/api/shadow/levtier")
def shadow_levtier():
    """#20 币安官方永续保证金档位收紧公告做空影子子账本状态（纸面，不计入主账本）。"""
    from . import levtier_shadow
    return ok(levtier_shadow.status())


@app.get("/api/shadow/marginadd")
def shadow_marginadd():
    """#21 币安官方杠杆新增交易对公告做空影子子账本状态（纸面，不计入主账本）。"""
    from . import marginadd_shadow
    return ok(marginadd_shadow.status())


@app.get("/api/shadow/unlock")
def shadow_unlock():
    """#17 代币解锁前 72h 做空（BTC 对冲）影子子账本状态（纸面，不计入主账本）。"""
    from . import unlock_shadow
    return ok(unlock_shadow.status())


@app.get("/api/shadow/btcwit")
def shadow_btcwit():
    """#18 BTC 区块见证占比 4h 突发顺势影子子账本状态（纸面，不计入主账本）。"""
    from . import btcwit_shadow
    return ok(btcwit_shadow.status())


@app.get("/api/shadow/stinkbid")
def shadow_stinkbid():
    """#25 深度挂单接针（maker 限价 6σ）做多 12h 影子子账本状态（纸面，不计入主账本）。"""
    from . import stinkbid_shadow
    return ok(stinkbid_shadow.status())


@app.get("/api/shadow/ctaflow")
def shadow_ctaflow():
    """#27 cta_flow_follow_1h 影子（默认关，只在 QTW_SHADOW_CTAFLOW=1 的纸面实例运行）。"""
    from . import ctaflow_shadow
    return ok(ctaflow_shadow.status())


@app.get("/api/shadow/rotation")
def shadow_rotation():
    """#28 idio_pump_rotation_1h 影子（默认关，只在 QTW_SHADOW_ROTATION=1 的纸面实例运行）。"""
    from . import rotation_shadow
    return ok(rotation_shadow.status())


@app.get("/api/shadow/wkndrange")
def shadow_wkndrange():
    """#29 weekend_range_fade_1h 影子（默认关，只在 QTW_SHADOW_WKNDRANGE=1 的纸面实例运行）。"""
    from . import wkndrange_shadow
    return ok(wkndrange_shadow.status())


@app.get("/api/shadow/dipcombo")
def shadow_dipcombo():
    """#26 急跌接盘组合（#14 ×0.5 + #25）只读合成视图（纸面，默认关；QTW_SHADOW_DIPCOMBO=1 才返回合成权益）。"""
    from . import dipcombo
    return ok(dipcombo.status())


@app.get("/api/shadow/trades")
def shadow_trades():
    """影子子账本（#13 / #14 等候选策略）的开平记录。只做纸面记录，和主账本完全分开。"""
    from . import shadow
    return ok(shadow.trade_rows())


# ---------------- 运行时自适应 / 热加载 ----------------
@app.get("/api/adaptive")
def adaptive_status():
    """当前生效参数（含自动调参覆盖）、最近一次自适应时间、自适应开关、热加载状态与最近参数变更。"""
    from . import adaptive, hotreload
    cfg = S.load()
    return ok({**adaptive.status(cfg), "hot_reload": {**hotreload.status(), "enabled": bool(cfg["strategy"].get("hot_reload", True))},
               "recent_changes": adaptive.recent_changes(15)})


@app.post("/api/adaptive/retune")
def adaptive_retune_now():
    """立即在后台跑一次自动调参（需已开启 auto_retune）。只用官方公共 K 线、只写参数，不下单。"""
    from . import adaptive
    cfg = S.load()
    if not cfg["strategy"].get("auto_retune"):
        raise HTTPException(400, "自动调参未开启（风控 → 策略参数 → 自动调参）")
    with adaptive._rt_lock:
        if adaptive._rt["running"]:
            return ok({"started": False, "reason": "已在运行"})
    import threading as _th
    def _job():
        try:
            adaptive._rt["running"] = True
            res = adaptive.run_retune(cfg)
            adaptive._rt.update(last_result={k: res[k] for k in ("asof", "params", "reason")}, last_error="")
            worker.kick("auto_retune")
        except Exception as e:  # noqa: BLE001
            adaptive._rt["last_error"] = str(e)[:300]
        finally:
            adaptive._rt["running"] = False
    _th.Thread(target=_job, name="qtw-retune-now", daemon=True).start()
    return ok({"started": True})


# ---------------- 设置 / 密钥 ----------------
@app.get("/api/settings")
def get_settings():
    return ok(S.load())


@app.put("/api/settings")
def put_settings(patch: dict = Body(...)):
    patch.pop("live", None)  # 实盘相关只能走 /api/live
    # 有纸面持仓时禁止切换行情源：入场价/止损应按同一交易所公共价计价，避免 OKX↔Gate 混用
    if "venue" in patch:
        cur = S.load()
        want = str(patch.get("venue") or "").lower()
        if want in ("okx", "gate") and want != cur.get("venue"):
            bk = engine.book(cur)
            if bk.positions:
                n = len(bk.positions)
                raise HTTPException(
                    409,
                    f"当前有 {n} 个纸面持仓，不能切换行情源。请先平仓（紧急停止）或重置账本后再切换 OKX / Gate。",
                )
    try:
        out = S.update(patch)
        realtime.invalidate_cfg()
        return ok(out)
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, str(e)) from e


@app.put("/api/live")
def put_live(body: dict = Body(...)):
    """切换纸面/实盘。开启实盘必须同时提交确认语；关闭随时可以。"""
    cur = S.load()["live"]
    new = {**cur, **{k: body[k] for k in ("mode", "live_enabled", "okx_demo", "gate_testnet", "confirm_phrase") if k in body}}
    if "live_enabled" in body:
        new["live_enabled"] = S._as_bool(body["live_enabled"])
    if new["mode"] == "live" or new["live_enabled"]:
        if new.get("confirm_phrase") != S.LIVE_CONFIRM_PHRASE:
            raise HTTPException(400, f"开启实盘需要输入确认语：{S.LIVE_CONFIRM_PHRASE}")
    else:
        new["confirm_phrase"] = ""
    try:
        cfg = S.update({"live": new})
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, str(e)) from e
    okk, reasons = guard.check(cfg, cfg["venue"])
    return ok({"live": cfg["live"], "live_gate_open": okk, "live_block_reasons": reasons})


@app.get("/api/keys")
def keys_status():
    return ok(vault.status())


@app.put("/api/keys/{exchange}")
def keys_put(exchange: str, body: dict = Body(...)):
    try:
        vault.set_keys(exchange, body)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return ok(vault.status())


@app.delete("/api/keys/{exchange}")
def keys_delete(exchange: str):
    vault.delete_keys(exchange)
    return ok(vault.status())


@app.post("/api/keys/{exchange}/test")
def keys_test(exchange: str):
    """只读连通性测试：查询余额，不下单。"""
    k = vault.get_keys(exchange)
    if not k:
        raise HTTPException(400, "密钥未完整配置")
    cfg = S.load()
    try:
        if exchange == "okx":
            from .live.okx import OkxTrader
            r = OkxTrader(k, demo=cfg["live"]["okx_demo"]).balance()
            n = len((r.get("data") or [{}])[0].get("details", []))
        else:
            from .live.gate import GateTrader
            r = GateTrader(k).balance()
            n = len(r) if isinstance(r, list) else 0
        return ok({"ok": True, "message": f"连接成功（只读），返回 {n} 个币种余额"})
    except Exception as e:  # noqa: BLE001
        return ok({"ok": False, "message": str(e)[:300]})


# ---------------- 回测 ----------------
def _bt_payload(run: dict, eqdf: pd.DataFrame, trades: pd.DataFrame) -> dict:
    step = max(1, len(eqdf) // 800)
    return {"run_id": run["run_id"], "summary": run["summary"], "data_errors": run.get("data_errors", {}),
            "generated_at": run["created_at"], "generated_at_la": la(pd.Timestamp(run["created_at"]).to_pydatetime()),
            "generated_at_sh": sh(pd.Timestamp(run["created_at"]).to_pydatetime()),
            "equity": [{"time": int(pd.Timestamp(r.time).timestamp()), "equity": r.equity, "drawdown": r.drawdown}
                       for r in eqdf.iloc[::step].itertuples()],
            "trades": trades.to_dict("records")}


@app.post("/api/backtest")
def backtest(body: dict = Body(default={})):
    cfg = S.load()
    if body.get("venue") in ("okx", "gate"):
        cfg["venue"] = body["venue"]
    for k in ("fast_ma", "slow_ma", "atr_stop_mult", "confirm_bars"):
        if body.get(k) is not None:
            cfg["strategy"][k] = body[k]
    if body.get("symbols"):  # 可选：只回测选中的币种（默认用当前交易币种选择）
        cfg["symbols"] = [str(x).upper() for x in body["symbols"]]
    try:
        cfg = S.validate(cfg)
        bars = int(body.get("bars", 1500))
    except (ValueError, KeyError, TypeError) as e:  # 参数错误返回 400 + 中文原因，而不是 500
        raise HTTPException(400, str(e)) from e
    bars = max(cfg["strategy"]["slow_ma"] + 50, min(5000, bars))
    if not _bt_lock.acquire(blocking=False):
        raise HTTPException(409, "已有回测在运行")
    try:
        frames, errs = mcache.many(cfg["venue"], cfg["symbols"], cfg["strategy"]["interval"], bars)
        if not frames["spot"] or not frames["perp"]:
            raise HTTPException(502, f"官方公共行情获取失败（不会用任何替代数据）：{errs}")
        fund, fund_info = None, {}
        try:  # 官方历史资金费率（永续多空都计）；拿不到就不计，并在结果里注明
            from . import leverage as LV
            t0 = min(int(pd.Timestamp(d["open_time"].iloc[0]).value // 1_000_000) for d in frames["perp"].values())
            fund, fund_info = LV.funding_series(cfg["venue"], list(frames["perp"]), t0, fetch=True)
        except Exception as e:  # noqa: BLE001
            fund_info = {"error": str(e)[:200]}
        # 标的里没有 BTCUSDT 时单独取 BTC 现货供体制过滤（与模拟盘 / 实盘引擎同口径）
        btc_df, btc_err = btc_spot_for_regime(cfg, frames, bars)
        if btc_err:
            errs = {**errs, "BTCUSDT(regime)": btc_err}
        try:
            res = run_backtest(frames, cfg, funding=fund, btc_spot=btc_df)
        except ValueError as e:
            raise HTTPException(502, f"{e}；行情错误：{errs}") from e
        prov = mcache.data_provenance(frames)
        created = iso(utcnow())
        summ = {**res["summary"], "venue": cfg["venue"], **prov, "bars_requested": bars,
                "funding_source": "；".join(f"{k}: {v}" for k, v in fund_info.items())[:600],
                "data_errors": "; ".join(f"{k}: {v}" for k, v in errs.items())}
        eqdf, tr = res["equity"], res["trades"]
        with db.tx() as c:
            cur = c.execute("INSERT INTO backtest_runs(created_at,venue,data_source,fetched_at,params,summary) VALUES(?,?,?,?,?,?)",
                            (created, cfg["venue"], prov["data_source"], prov["fetched_at"],
                             db.dumps({"strategy": cfg["strategy"], "risk": cfg["risk"], "fees": cfg["fees"],
                                       "symbols": cfg["symbols"], "bars": bars}), db.dumps(clean(summ))))
            run_id = cur.lastrowid
            c.executemany("INSERT INTO backtest_equity VALUES(?,?,?,?,?,?,?)",
                          [(run_id, r.time, r.equity, r.drawdown, r.gross_exposure, r.net_exposure, int(r.positions))
                           for r in eqdf.itertuples()])
            cols = ["symbol", "market", "side", "entry_time", "entry_price", "qty", "notional_usdt", "stop_price", "exit_time",
                    "exit_price", "exit_reason", "pnl_usdt", "fees_usdt", "return_pct", "bars_held", "status"]
            c.executemany(f"INSERT INTO backtest_trades(run_id,seq,{','.join(cols)}) VALUES({','.join('?' * (len(cols) + 2))})",
                          [(run_id, i, *[clean(getattr(r, k)) for k in cols]) for i, r in enumerate(tr.itertuples())])
        _export_bt(run_id, summ, eqdf, tr, cfg["venue"], prov)
        return ok(_bt_payload({"run_id": run_id, "summary": {**summ, "run_id": run_id}, "created_at": created,
                               "data_errors": errs}, eqdf, tr))
    finally:
        _bt_lock.release()


def _export_bt(run_id, summ, eqdf, tr, venue, prov):
    d = OUTPUT_DIR / "backtest"
    d.mkdir(parents=True, exist_ok=True)
    tag = {"run_id": run_id, "venue": venue, "data_source": prov["data_source"], "fetched_at": prov["fetched_at"]}
    eqdf.assign(**tag).to_csv(d / "backtest_equity.csv", index=False)
    tr.assign(**tag, price_market=tr["market"]).to_csv(d / "backtest_trades.csv", index=False)
    pd.DataFrame([{"metric": k, "value": v} for k, v in {"run_id": run_id, **summ}.items()]).to_csv(
        d / "backtest_summary.csv", index=False)


@app.get("/api/backtest/latest")
def backtest_latest():
    r = db.query("SELECT * FROM backtest_runs ORDER BY run_id DESC LIMIT 1")
    if not r:
        return ok({})
    run = r[0]
    run["summary"] = {**json.loads(run["summary"]), "run_id": run["run_id"]}
    eqdf = pd.DataFrame(db.query("SELECT time, equity, drawdown FROM backtest_equity WHERE run_id=? ORDER BY time", (run["run_id"],)))
    tr = pd.DataFrame(db.query("SELECT * FROM backtest_trades WHERE run_id=? ORDER BY seq", (run["run_id"],)))
    tr = tr.drop(columns=["run_id", "seq"], errors="ignore").fillna({"exit_time": "", "exit_reason": ""})
    return ok(_bt_payload(run, eqdf, tr))


@app.get("/api/backtest/runs")
def backtest_runs():
    rows = db.query("SELECT run_id, created_at, venue, data_source, fetched_at, summary FROM backtest_runs ORDER BY run_id DESC LIMIT 50")
    for r in rows:
        sm = json.loads(r.pop("summary"))
        r.update({k: sm.get(k) for k in ("total_return", "max_drawdown", "sharpe", "win_rate", "start_time", "end_time", "bars")})
    return ok(rows)


# ---------------- 实时推送（SSE） ----------------
def _forming_alt(venue: str) -> dict:
    """另一家交易所的实时 K 线（指标页可选 Gate / OKX；只读展示）。"""
    other = "gate" if venue == "okx" else "okx"
    try:
        return {"venue": other, "forming": (stream.snapshot(other) or {}).get("forming") or {}}
    except Exception:  # noqa: BLE001
        return {"venue": other, "forming": {}}


def _live_payload() -> dict:
    cfg = S.load()
    bk = engine.book(cfg)
    eq = bk.equity()
    snap = stream.snapshot(cfg["venue"])
    st = stream.status(cfg["venue"])
    return clean({
        "time": iso(utcnow()), "venue": cfg["venue"], "interval": cfg["strategy"]["interval"],
        "stream": {k: v for k, v in st.items() if k != "connections"},
        "connections": [{k: c.get(k) for k in ("name", "status", "url", "last_msg", "last_msg_age_sec", "reconnects", "last_error")}
                        for c in st.get("connections") or []],
        "prices": snap["prices"], "forming": snap["forming"],
        "forming_alt": _forming_alt(cfg["venue"]),
        "mark_candles": snap.get("mark_candles") or {},
        "paper": {"equity": eq, "realized": bk.realized, "unrealized": eq - bk.realized, "gross": bk.gross(), "margin_used": bk.margin_used(),
                  "net": bk.net(), "total_pnl": eq - bk.starting,
                  "positions": {p.symbol: {"mark": p.mark_price, "mark_time": p.mark_time, "source": p.mark_source,
                                           "entry": p.entry_price, "upnl": p.upnl(), "upnl_pct": p.upnl_pct(),
                                           "weight": (p.qty * p.mark_price / eq) if eq else 0,
                                           "notional": p.qty * p.mark_price} for p in bk.positions.values()}},
        "worker": {k: v for k, v in worker.status().items() if k != "last_result"},
    })


@app.get("/api/stream")
async def sse():
    async def gen():
        last, beat = -1, 0.0
        yield "retry: 3000\n\n"
        while True:
            v = stream.version()
            now = asyncio.get_running_loop().time()
            if v != last or now - beat > 10:
                last, beat = v, now
                yield f"event: tick\ndata: {json.dumps(_live_payload(), ensure_ascii=False)}\n\n"
            await asyncio.sleep(1.5)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/stream/status")
@app.get("/api/market/status")
def stream_status():
    """Live WS/REST stream health. /api/market/status is a monitoring alias."""
    cfg = S.load()
    return ok(stream.status(cfg["venue"]))


@app.get("/api/config")
def config_alias():
    """Monitoring alias → non-secret settings (same as GET /api/settings)."""
    return ok(S.load())


EXPORTS = {"signals": "signals.csv", "paper_positions": "paper_positions.csv", "paper_fills": "paper_fills.csv",
           "paper_trades": "paper_trades.csv", "paper_orders": "paper_orders.csv",
           "paper_ledger": "paper_ledger.csv", "backtest_equity": "backtest/backtest_equity.csv",
           "backtest_trades": "backtest/backtest_trades.csv", "backtest_summary": "backtest/backtest_summary.csv"}


@app.get("/api/export/{name}.csv")
def export(name: str):
    if name not in EXPORTS:
        raise HTTPException(404)
    if name.startswith("paper"):
        engine.export_paper_csv(S.load())
    p = OUTPUT_DIR / EXPORTS[name]
    if not p.exists():
        raise HTTPException(404, "尚未生成，请先运行对应功能")
    return FileResponse(p, media_type="text/csv; charset=utf-8", filename=p.name)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
# 全景交易情况：kean 的 Gate 公共行情 3D 看板（纯静态，浏览器直连 Gate 公共 API / WS，
# 不经过后端、不需要 API Key）。/panorama 自动跳到 /panorama/。
app.mount("/panorama", StaticFiles(directory=STATIC_DIR / "panorama", html=True), name="panorama")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")
