"""系统化信号 → 进出场时机 → 纸面执行（默认）/ 实盘（三重闸门）。"""
from __future__ import annotations

import csv
import logging
import math
import threading

import numpy as np
import pandas as pd

from . import settings as S
from .live import guard
from .market import MarketDataError, get_client
from .market import cache as mcache
from .market.base import INTERVAL_MS
from . import db
from . import signal_log
from .paper import ORDER_COLS, PaperBook
from .paths import OUTPUT_DIR
from .backtest import short_breaker
from .risk import cap_at_entry, scale_to_room, size
from . import leverage as LV
from . import lending as LENDING
from . import custody as CUSTODY
from . import cryptoeq as CRYPTOEQ
from . import usd_gate as USDG
from . import cp_gate as CPG
from . import mof_gate as MOFG
from . import backstop_gate as BSG
from . import levtok_gate as LTG
from . import btcgold_gate as BGC
from . import cfpb_gate as CFG
from . import voldom_gate as VDG
from . import volfb_gate as FBG
from . import warmstart as WS
from .strategy import bar_close_equity, btc_regime_blocks_long, regime_vote_lengths, combine, es_tail_mult, hedge_pair_mask, side_crowd_scales, indicators, last_cross, ls_parity_scales, market_of, name_vol_mult, port_vol_factor, side_of, trend_ok, chop_ok, elder_short_ok
from .timeutil import iso, la, sh, utcnow

log = logging.getLogger(__name__)
ADVICE = {1: "做多", -1: "做空", 0: "空仓"}
MARKET_CN = {"spot": "现货", "perp": "USDT 永续", "-": "—"}
# 进程内运行状态：热加载（qtw/hotreload.py 重载本模块）时沿用同一对象 —— 账本、锁、计价标记、停机缺口起点都不重建，
# 否则重载瞬间会出现第二个 PaperBook / 第二把周期锁。纯缓存（_SB_CACHE 等）重载后清空、按新代码重算。
_BOOK: PaperBook | None = globals().get("_BOOK")
_BOOK_LOCK = globals().get("_BOOK_LOCK") or threading.Lock()
CYCLE_LOCK = globals().get("CYCLE_LOCK") or threading.Lock()


def book(cfg: dict | None = None) -> PaperBook:
    global _BOOK
    with _BOOK_LOCK:
        if _BOOK is None:
            cfg = cfg or S.load()
            _BOOK = PaperBook(cfg["risk"]["starting_equity_usdt"], cfg["fees"].get("taker_bps", 4.0),
                              fee_by_market={m: S.taker_rate(cfg, m) for m in ("spot", "perp")})
        elif cfg:
            _BOOK.set_fees(float(cfg["fees"].get("taker_bps", 4.0)) / 10_000, {m: S.taker_rate(cfg, m) for m in ("spot", "perp")})
            if _ALIVE["ms"] is None:
                _ALIVE["ms"] = _alive_from_book(_BOOK)  # 停机缺口起点：重启前最后一次持久化的标记时间（WS 计价覆盖前）
        if cfg:
            _MARK["venue"] = cfg["venue"]
        return _BOOK


_MARK = globals().get("_MARK") or {"venue": None, "dirty": False}


def mark_from_stream(q) -> None:
    """WS/REST 实时报价回调：只给“同交易所 + 同市场”的纸面持仓计价（现货多用现货价，永续空用永续标记价）。"""
    if _BOOK is None or q.venue.lower() != _MARK["venue"]:
        return
    p = _BOOK.positions.get(q.symbol)
    if p and p.market == q.market:
        _BOOK.mark(q.symbol, q.price, iso(q.ts), q.data_source)
        _MARK["dirty"] = True


def persist_marks() -> bool:
    if _BOOK is not None and _MARK["dirty"]:
        _MARK["dirty"] = False
        _BOOK.save()
        return True
    return False


def _init_stop(p) -> float:
    v = float(getattr(p, "init_stop", 0) or 0)
    return v if v > 0 else float(p.stop_price)


def take_profit_hit(p, px: float, st: dict) -> bool:
    """固定止盈（与回测同一公式）：目标价 = 入场价 ± tp_r × |入场价 − 初始止损|；tp_r = 0 关闭。"""
    k = float(st.get("tp_r", 0) or 0)
    R = abs(p.entry_price - _init_stop(p))
    if k <= 0 or R <= 0:
        return False
    return p.direction * (px - (p.entry_price + p.direction * k * R)) >= 0


def partial_tp_price(p, st: dict) -> float:
    """分批止盈价（与回测 backtest.partial_tp_target 同一公式）：入场价 ± tp_partial_r × R0。未持仓 / R0 = 0 返回 NaN。"""
    from .backtest import partial_tp_target
    return partial_tp_target(p.side, p.entry_price, _init_stop(p), float(st.get("tp_partial_r", 2.0) or 2.0))


def breakeven_price(p, st: dict, fee_rate: float) -> float:
    from .backtest import breakeven_stop
    return breakeven_stop(p.side, p.entry_price, fee_rate, bool(st.get("tp_be_fees", True)))


def exit_rule_cn(side: str, st: dict) -> str:
    """信号离场条件（白话）。"""
    k = int(st.get("confirm_bars", 1) or 1)
    iv = st.get("interval", "4h")
    if side == "long":
        return f"{iv} 收盘快线下穿慢线即平多（下一根开盘）"
    if side == "short":
        return f"{iv} 收盘快线上穿慢线即平空（下一根开盘）"
    return f"快慢线同向 {k} 根收盘确认后入场" if k > 1 else "快慢线交叉确认后入场"


def lot_floor(cfg: dict, sym: str, market: str, qty: float, px: float | None = None) -> float:
    """按交易所官方下单精度向下取整（qtw/lots.py）。精度拿不到时不下单（返回 0），绝不猜。"""
    from . import lots
    try:
        return lots.floor_qty(qty, lots.spec(cfg["venue"], sym, market), px)
    except Exception as e:  # noqa: BLE001
        log.warning("下单精度不可用 %s %s：%s", sym, market, e)
        return 0.0


def _exit_checks(cfg: dict, bk, s: str, p, px: float, kind: str, q, events: list, tag: str = "") -> bool:
    """CYCLE_LOCK 已持有。止损（ATR止损 / 保本止损）→ 固定止盈 → 分批止盈；与回测第 3 步同一顺序。
    返回 True 表示整仓已平。分批止盈按官方精度取整数量、吃单费率记账；剩余低于最小下单量时整仓止盈。"""
    st = cfg.get("strategy") or {}
    venue = cfg["venue"]
    side, mkt = p.side, p.market
    lq = float(getattr(p, "liq_price", 0) or 0)
    if mkt == "perp" and lq > 0 and ((side == "long" and px <= lq) or (side == "short" and px >= lq)):
        # 逐仓强平（标记价触及强平价）：正常情况下止损先触发，走到这里说明跳空 / 行情断档
        qty = p.qty
        bk.blocks[s] = p.direction
        pnl = bk.liquidate(s, px, kind, venue, data_source=q.data_source, price_time=iso(q.ts))
        _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", qty, px)
        events.append(f"{s} 强制平仓{('多' if side == 'long' else '空')} {qty:.6g} @ {px:g}（逐仓强平价 {lq:.6g}{tag}，损失保证金 {pnl:+.2f}）")
        return True
    hit = (side == "long" and px <= p.stop_price) or (side == "short" and px >= p.stop_price)
    if hit or take_profit_hit(p, px, st):
        why = ("保本止损" if p.be_moved else "ATR止损") if hit else "止盈"
        if hit or not st.get("tp_reentry", False):
            bk.blocks[s] = p.direction
        qty = p.qty
        pnl = bk.close(s, px, kind, why, venue, data_source=q.data_source, price_time=iso(q.ts))
        _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", qty, px)
        events.append(f"{s} 平{('多' if side == 'long' else '空')} {qty:.6g} @ {px:g}（{why}{tag}，盈亏 {pnl:+.2f}）")
        return True
    if st.get("tp_partial") and not p.tp_done:
        pt = partial_tp_price(p, st)
        if pt == pt and p.direction * (px - pt) >= 0:
            frac = float(st.get("tp_frac", 0.5) or 0.5)
            dq = lot_floor(cfg, s, mkt, p.qty * frac, px)
            rest = lot_floor(cfg, s, mkt, p.qty - dq, px)
            label = f"止盈（{float(st.get('tp_partial_r', 2.0)):g}R 平 {frac:.0%}）"
            if dq <= 0 or rest <= 0:  # 拆不开（低于最小下单量）：整仓止盈
                qty = p.qty
                pnl = bk.close(s, px, kind, "止盈", venue, data_source=q.data_source, price_time=iso(q.ts))
                _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", qty, px)
                bk.blocks[s] = p.direction
                events.append(f"{s} 平{('多' if side == 'long' else '空')} {qty:.6g} @ {px:g}（止盈·仓位太小无法分批{tag}，盈亏 {pnl:+.2f}）")
                return True
            res = bk.resize(s, p.qty - dq, px, kind, label, venue, data_source=q.data_source, price_time=iso(q.ts))
            _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", res["qty"], px)
            p.tp_done = 1
            msg = f"{s} 止盈{('多' if side == 'long' else '空')} {res['qty']:.6g} @ {px:g}（{label}{tag}，已实现 {res['pnl']:+.2f}）"
            if st.get("tp_breakeven"):
                be = breakeven_price(p, st, bk.fee_for(mkt))
                if p.direction * (be - p.stop_price) > 0:
                    p.stop_price, p.be_moved = be, 1
                    msg += f"；剩余止损移到保本 {be:.6g}"
            relever(cfg, bk, s)
            bk.save()
            events.append(msg)
    return False


def relever(cfg: dict, bk, s: str) -> None:
    """开仓 / 加仓 / 调仓 / 移动止损后、以及每个信号周期，重算该永续仓的杠杆、保证金与强平价：
    L_eff = min(设置, 交易所上限, 止损相对加权均价先于强平的安全上限)，见 qtw/leverage.pick、qtw/margin.py。"""
    p = bk.positions.get(s)
    if not p or p.market != "perp":
        return
    lv = LV.pick(p.side, p.entry_price, p.stop_price, float(cfg["risk"].get("perp_leverage", 1) or 1), cfg["venue"], s,
                 fee=bk.fee_for("perp"), notional=p.qty * p.entry_price)
    lev = lv["lev"]  # 已含「止损先于强平」与交易所上限；设置改动后旧仓也会调到新倍数（逐仓可随时调杠杆）
    cur = float(p.leverage or 1)
    liq = LV.liq_price(p.side, p.entry_price, lev, lv["mmr"] + bk.fee_for("perp"))
    mk = float(p.mark_price or 0)
    if lev > cur and mk > 0 and p.direction * (mk - p.stop_price) <= 0 or lev > cur and mk > 0 and p.direction * (mk - liq) <= 0:
        return  # 标记价已越过止损 / 新强平价：交易所不允许这样加杠杆，保持原倍数
    bk.set_leverage(s, lev, liq, lv["reason"])


def apply_funding(cfg: dict, bk) -> list[str]:
    """资金费结算（事件驱动：每次信号周期 = 每根 K 线收盘时补算已过去的结算点）：
    对每个永续持仓，按交易所官方已结算费率，金额 = −方向 × 费率 × 数量 × 标记价。拿不到费率就跳过（不编造）。"""
    perps = {s: p for s, p in bk.positions.items() if p.market == "perp"}
    pend = list(getattr(bk, "funding_pending", []) or [])
    if not perps and not pend:
        return []
    since = min([int(p.funding_ms or 0) for p in perps.values()] + [int(e["from_ms"]) for e in pend])
    try:
        rows, _ = LV.funding_series(cfg["venue"], sorted(set(perps) | {e["symbol"] for e in pend}), since, fetch=True,
                                    proxy_gate_for_okx=False)
    except Exception as e:  # noqa: BLE001
        log.warning("资金费率拉取失败：%s", e)
        return []
    out = []
    if pend:  # 已平仓位在持仓期内、平仓时尚未公布的结算点（见 PaperBook.apply_pending_funding）
        tot = bk.apply_pending_funding(rows)
        if tot:
            out.append(f"已平永续仓补记资金费 {tot:+.4f} U")
        bk.save()
    for s, p in perps.items():
        tot = 0.0
        for t_ms, r in rows.get(s, []):
            if t_ms > int(p.funding_ms or 0) and t_ms <= int(utcnow().timestamp() * 1000):
                tot += bk.apply_funding(s, r, float(p.mark_price), t_ms)
        if tot:
            out.append(f"{s} 资金费 {tot:+.4f} U（{'多' if p.side == 'long' else '空'}·永续）")
    return out


# ---------------------------------------------------------------------------
# 停机缺口止损补扫（主账本 4h）。2026-11-29 纸面 vs 回测对账发现：box 暂停 / 进程停摆期间（2026-11-23 13:57 →
# 11-27 14:48 UTC）官方 K 线已越过 ATR 止损（11-23 12:00 那根 BTC 高 64570 > 止损 64204），回测按止损离场并锁定同向再入场，
# 纸面恢复后只用「当前价」检查止损，价格已回落 → 仓位被继续持有，账本状态与回测分叉（8793–8798 同窗口 +45~+55 U 全来自这里）。
# 规则（与影子账「到期补平」同口径，绝不伪造历史成交）：活跃间隔 > GAP_SWEEP_SEC 时，用官方公开 1h K 线（已收盘，
# 区间与缺口相交的每一根）检查持仓止损是否在缺口内被触及；触及 → 立即按当前实时价平仓（原因仍记 ATR止损 / 保本止损，
# 以便止损锁与回测一致），事件里写明缺口内哪根 K 线、极值与止损价。取不到 K 线 → 跳过该币（失败开放，维持原行为）。
GAP_SWEEP_SEC = 900
_ALIVE: dict = globals().get("_ALIVE") or {"ms": None}
_H_MS = 3_600_000


def _ms(ts) -> int | None:
    try:
        return int(pd.Timestamp(ts).timestamp() * 1000) if ts else None
    except (ValueError, TypeError):
        return None


def _alive_from_book(bk) -> int | None:
    """账本里最后一次持久化的标记时间（毫秒）；没有持仓 / 没有标记返回 None。"""
    ts = [m for m in (_ms(getattr(p, "mark_time", "")) for p in bk.positions.values()) if m]
    return max(ts) if ts else None


def _gap_candles(venue: str, sym: str, market: str, from_ms: int, now_ms: int) -> pd.DataFrame:
    n = int(min(400, max(3, (now_ms - from_ms) // _H_MS + 3)))
    return get_client(venue).candles(sym, "1h", limit=n, market=market)


def gap_stop_hits(bk, venue: str, since_ms: int, now_ms: int, fetch=None) -> dict:
    """缺口 (since_ms, now_ms) 内官方 1h K 线是否触及各持仓止损。返回 {symbol: {bar, extreme, stop}}（只含触及的）。
    每个持仓的缺口起点 = max(since_ms, 入场时间)；与缺口相交的已收盘 K 线都算（含缺口起点所在那一小时）。"""
    fetch = fetch or _gap_candles
    out = {}
    for s, p in list(bk.positions.items()):
        f0 = max(int(since_ms), _ms(p.entry_time) or int(since_ms))
        if now_ms - f0 < GAP_SWEEP_SEC * 1000:
            continue
        try:
            df = fetch(venue, s, p.market, f0, now_ms)
        except Exception as e:  # noqa: BLE001 —— 拿不到官方 K 线：不猜，维持原持仓
            log.warning("停机缺口止损补扫 %s K 线获取失败：%s", s, e)
            continue
        if df is None or len(df) == 0:
            continue
        ot = pd.to_datetime(df["open_time"], utc=True)
        om = ((ot - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy(dtype="int64")  # 与 ns / us 精度无关
        m = (om + _H_MS > f0) & (om < now_ms)
        if not m.any():
            continue
        sub = df[m]
        if p.side == "short":
            hit = sub[sub["high"].astype(float) >= float(p.stop_price)]
            col = "high"
        else:
            hit = sub[sub["low"].astype(float) <= float(p.stop_price)]
            col = "low"
        if len(hit):
            r = hit.iloc[0]
            out[s] = {"bar": iso(pd.Timestamp(r["open_time"]).to_pydatetime()), "extreme": float(r[col]), "stop": float(p.stop_price)}
    return out


GAP_AUDIT_MIN_SEC = 3600   # 账本快照空档 ≥ 1 小时 = 进程没在跑（运行中每几分钟到半小时至少写一次快照）


def ledger_offline_gaps(bk, until_ms: int, min_sec: int = GAP_AUDIT_MIN_SEC) -> list[tuple[int, int]]:
    """paper_ledger 相邻两次快照间隔 ≥ min_sec 的空档 [(起 ms, 止 ms)]，只取止点 ≤ until_ms 的（之后的由 sweep_gap_stops 管）。"""
    ts = [m for m in (_ms(r["time"]) for r in bk._q("SELECT time FROM paper_ledger ORDER BY id")) if m]
    ts.sort()
    return [(a, b) for a, b in zip(ts, ts[1:]) if b - a >= min_sec * 1000 and b <= until_ms]


def gap_audit_hits(bk, venue: str, gaps: list[tuple[int, int]], now_ms: int, fetch=None) -> dict:
    """历史停机段内官方 1h K 线是否触及各持仓止损（只看入场之后的停机段）。返回 {symbol: {bar, extreme, stop, gap}}。
    保本已移动的仓位用初始止损判定（更宽，越过它则当时无论哪个止损生效都已触发）。"""
    fetch = fetch or _gap_candles
    out = {}
    for s, p in list(bk.positions.items()):
        e0 = _ms(p.entry_time)
        mine = [(max(a, e0 or a), b) for a, b in gaps if b > (e0 or a)]
        mine = [(a, b) for a, b in mine if b - a >= GAP_SWEEP_SEC * 1000]
        if not mine:
            continue
        try:
            df = fetch(venue, s, p.market, min(a for a, _ in mine), now_ms)
        except Exception as e:  # noqa: BLE001 —— 拿不到官方 K 线：不猜，维持原持仓
            log.warning("历史停机缺口止损补审 %s K 线获取失败：%s", s, e)
            continue
        if df is None or len(df) == 0:
            continue
        ot = pd.to_datetime(df["open_time"], utc=True)
        om = ((ot - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy(dtype="int64")
        stop = float(p.init_stop if getattr(p, "be_moved", False) and getattr(p, "init_stop", None) else p.stop_price)
        col = "high" if p.side == "short" else "low"
        vals = df[col].astype(float).to_numpy()
        for a, b in mine:
            m = (om + _H_MS > a) & (om < b)
            idx = [i for i in range(len(om)) if m[i] and (vals[i] >= stop if p.side == "short" else vals[i] <= stop)]
            if idx:
                i = idx[0]
                out[s] = {"bar": iso(pd.Timestamp(df["open_time"].iloc[i]).to_pydatetime()), "extreme": float(vals[i]),
                          "stop": stop, "gap": (iso(pd.Timestamp(a, unit="ms", tz="UTC").to_pydatetime()),
                                                iso(pd.Timestamp(b, unit="ms", tz="UTC").to_pydatetime()))}
                break
    return out


def _close_gap_hits(cfg: dict, bk, hits: dict, label: str) -> list[str]:
    venue = cfg["venue"]
    new: list[str] = []
    for s, h in hits.items():
        p = bk.positions.get(s)
        if p is None:
            continue
        try:
            px, kind, q = _quote(venue, s, p.market)
        except MarketDataError as e:
            log.warning("%s %s 报价失败，暂不平：%s", label, s, e)
            continue
        why = "保本止损" if p.be_moved else "ATR止损"
        bk.blocks[s] = p.direction
        qty, side, mkt = p.qty, p.side, p.market
        pnl = bk.close(s, px, kind, why, venue, data_source=q.data_source, price_time=iso(q.ts))
        _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", qty, px)
        gap = f"（停机 {h['gap'][0]} → {h['gap'][1]}）" if h.get("gap") else ""
        new.append(f"{s} 平{('多' if side == 'long' else '空')} {qty:.6g} @ {px:g}（{why}·{label}{gap}：官方 1h K 线 {h['bar']} "
                   f"{'最高' if side == 'short' else '最低'} {h['extreme']:g} 已越过止损 {h['stop']:g}，按当前实时价平，盈亏 {pnl:+.2f}）")
    return new


def gap_audit(cfg: dict, bk, events: list, now_ms: int | None = None, fetch=None) -> list[str]:
    """CYCLE_LOCK 已持有。可选（strategy.gap_audit，默认关）：持仓期内已结束的历史停机段补审止损。
    每个进程只做一次（打开开关后的第一次周期 / 止损轮询）；结果按当前实时价平仓 + 止损锁，与 sweep_gap_stops 同口径。"""
    if not (cfg.get("strategy") or {}).get("gap_audit", False) or _ALIVE.get("audited"):
        return []
    now_ms = int(now_ms if now_ms is not None else utcnow().timestamp() * 1000)
    _ALIVE["audited"] = now_ms
    if not bk.positions:
        return []
    gaps = ledger_offline_gaps(bk, now_ms)
    if not gaps:
        return []
    new = _close_gap_hits(cfg, bk, gap_audit_hits(bk, cfg["venue"], gaps, now_ms, fetch), "历史停机缺口补审")
    if new:
        log.warning("历史停机缺口止损补审：%s", "；".join(new))
    events.extend(new)
    return new


def sweep_gap_stops(cfg: dict, bk, events: list, now_ms: int | None = None, fetch=None) -> list[str]:
    """CYCLE_LOCK 已持有。距上次活跃超过 GAP_SWEEP_SEC → 补扫缺口内的止损触及并按当前实时价补平。返回新增事件。"""
    now_ms = int(now_ms if now_ms is not None else utcnow().timestamp() * 1000)
    since = _ALIVE["ms"] if _ALIVE["ms"] is not None else _alive_from_book(bk)
    _ALIVE["ms"] = now_ms
    if since is None or not bk.positions or now_ms - int(since) < GAP_SWEEP_SEC * 1000:
        return []
    new = _close_gap_hits(cfg, bk, gap_stop_hits(bk, cfg["venue"], int(since), now_ms, fetch), "停机缺口补平")
    if new:
        log.warning("停机缺口（%.1f 小时）止损补扫：%s", (now_ms - int(since)) / _H_MS, "；".join(new))
    events.extend(new)
    return new


def poll_stops(cfg: dict | None = None) -> list[str]:
    """Worker 周期之间用最新公共价检查 ATR 止损，避免最多等 interval_sec 才离场。

    只平仓已触及止损的纸面持仓；信号反转仍由 run_cycle 处理。拿不到报价就跳过该币。
    """
    events: list[str] = []
    if not CYCLE_LOCK.acquire(blocking=False):
        return events  # 正在跑完整周期，让 run_cycle 自己处理
    try:
        cfg = cfg or S.load()
        bk = book(cfg)
        venue = cfg["venue"]
        sweep_gap_stops(cfg, bk, events)
        gap_audit(cfg, bk, events)
        if not bk.positions:
            if events:
                bk.snapshot("；".join(events)[:240])
                export_paper_csv(cfg)
            return events
        touched = False
        for s, p in list(bk.positions.items()):
            try:
                px, kind, q = _quote(venue, s, p.market)
            except MarketDataError:
                continue
            bk.mark(s, px, iso(q.ts), q.data_source)
            touched = True
            _exit_checks(cfg, bk, s, p, px, kind, q, events, "·实时")
        if events:
            bk.snapshot("；".join(events)[:240])
            export_paper_csv(cfg)
        elif touched:
            bk.save()
        return events
    finally:
        CYCLE_LOCK.release()



def _quote(venue: str, sym: str, market: str):
    """真实公共报价：现货最新价 / 永续标记价。

    优先用官方公共 WebSocket 推送的最新值（≤ 30 秒内），否则走官方公共 REST。
    失败抛 MarketDataError，绝不回退到虚构价格。
    """
    from . import stream
    q = stream.latest(venue, sym, market, max_age_sec=30)
    if q is None:
        q = get_client(venue).quote(sym, market)
    return q.price, q.kind, q




_SB_CACHE: dict = {}


def _short_breaker_state(frames: dict, cfg: dict) -> dict:
    """空头熔断当前状态（影子只做空账本，按最新已收盘 K 线缓存）。失败时不熔断并给出原因。"""
    st = cfg["strategy"]
    if not st.get("short_breaker_bars") or not cfg["risk"].get("allow_perp_short"):
        return {"blocked_now": False, "trailing_pnl": 0.0, "bars": 0, "error": ""}
    try:
        last = max(str(df["open_time"].iloc[-1]) for m in frames.values() for df in m.values())
        key = (cfg["venue"], last, repr(sorted(st.items())), repr(sorted(cfg["risk"].items())), tuple(cfg["symbols"]), repr(sorted(cfg["fees"].items())))
        if key not in _SB_CACHE:
            _SB_CACHE.clear()
            r = short_breaker({"spot": frames.get("spot", {}), "perp": frames.get("perp", {})}, cfg)
            _SB_CACHE[key] = {"blocked_now": r["blocked_now"], "trailing_pnl": r["trailing_pnl"], "bars": r["bars"], "error": ""}
        return _SB_CACHE[key]
    except Exception as e:  # noqa: BLE001 — 熔断只是附加过滤，数据不足时不阻断主流程
        log.warning("空头熔断计算失败：%s", e)
        return {"blocked_now": False, "trailing_pnl": 0.0, "bars": int(st.get("short_breaker_bars") or 0), "error": str(e)}




def _held_row_without_signal(pos, eq: float, error: str, *, in_universe: bool, halted: bool) -> dict:
    """K 线不可用时仍展示持仓的真实止损与状态，避免持仓从信号列表消失。"""
    notional = abs(pos.qty * pos.mark_price)
    if halted:
        state = "halted"
    elif not in_universe:
        state = "held_outside"
    else:
        state = "holding"
    return {
        "symbol": pos.symbol, "market": pos.market, "market_cn": MARKET_CN.get(pos.market, pos.market),
        "side": pos.side, "signal": 0, "advice": ADVICE[pos.direction], "signal_market": pos.market,
        "ref_price": pos.mark_price, "ref_price_kind": "mark" if pos.market == "perp" else "last",
        "ref_price_time": pos.mark_time, "ref_price_source": pos.mark_source,
        "stop_price": pos.stop_price, "stop_source": "position", "stop_side": pos.side,
        "position_entry": pos.entry_price, "position_side": pos.side,
        "target_notional_usdt": notional, "target_qty": pos.qty,
        "target_weight": (notional / eq) if eq else 0,
        "risk_usdt": abs(pos.qty * (pos.stop_price - pos.mark_price)) if pos.direction * (pos.mark_price - pos.stop_price) > 0 else 0.0,
        "state": state, "in_universe": in_universe, "halted": halted,
        "error": "", "warning": error, "entry_timing": f"持有中：{pos.entry_time} 以 {pos.entry_price:g} 入场",
        "exit_timing": f"价格触及持仓止损 {pos.stop_price:g}（按入场价）时离场；信号因 K 线不可用暂无法判断",
    }


def _lending_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 OKX USDT 借贷利率闸门（默认关）：拉取 / 刷新官方小时利率缓存，返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ts/_rv 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("lending_gate_enabled", False)):
        return {"enabled": False, "blocked": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = LENDING.state(st, t_open)
    try:
        ts, rv = LENDING.series(fetch=False)
        out["_ts"], out["_rv"] = ts, rv
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    if out.get("rate_ts"):
        out["rate_time"] = iso(pd.Timestamp(out["rate_ts"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _custody_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 H.4.1 外国官方托管美债闸门（默认关）：刷新 FRED 官方缓存，返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ob/_vs 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("custody_gate_enabled", False)):
        return {"enabled": False, "blocked": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = CUSTODY.state(st, t_open)
    try:
        ob, vs = CUSTODY.series(CUSTODY.gate_cfg(st)["series"], fetch=False)
        out["_ob"], out["_vs"] = ob, vs
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _usd_gate_state(cfg: dict, frames: dict) -> dict:
    """可选美元广义指数做空闸门（默认关）：刷新 FRED DTWEXBGS 官方缓存（每 6 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ob/_vs 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("usd_gate_enabled", False)):
        return {"enabled": False, "blocked": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = USDG.state(st, t_open)
    try:
        ob, vs = USDG.series(fetch=False)
        out["_ob"], out["_vs"] = ob, vs
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _cp_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 H.15 商业票据融资利差闸门（默认关）：刷新 FRED DCPF3M / DTB3 官方缓存（每 6 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ob/_vs 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("cp_gate_enabled", False)):
        return {"enabled": False, "blocked": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = CPG.state(st, t_open)
    try:
        ob, vs = CPG.series(fetch=False)
        out["_ob"], out["_vs"] = ob, vs
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _mof_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 MoF 周度居民外债净买闸门（默认关）：刷新财务省官方缓存（每 6 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ob/_vs 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("mof_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = MOFG.state(st, t_open)
    try:
        ob, vs = MOFG.series(fetch=False)
        out["_ob"], out["_vs"] = ob, vs
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _backstop_gate_state(cfg: dict, frames: dict) -> dict:
    """可选美联储一级信贷周度闸门（默认关）：刷新 FRED 官方缓存（每 6 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ob/_vs 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("backstop_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = BSG.state(st, t_open)
    try:
        ob, vs = BSG.series(fetch=False)
        out["_ob"], out["_vs"] = ob, vs
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _voldom_gate_state(cfg: dict, frames: dict, venue: str) -> dict:
    """可选主流币成交额主导度闸门（默认关）：用本轮已取的官方永续 4h K 线（7 币池）算 BTC+ETH 成交额占比分位，
    返回最近已收盘信号 K 线开盘时间上的状态；7 币不全 / 历史不足时失败开放（不拦）。"""
    st = cfg["strategy"]
    if not bool(st.get("voldom_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    perp = frames.get("perp") or {}
    t_open = None
    try:
        for df in perp.values():
            if df is not None and len(df):
                v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    try:
        out = VDG.state(st, venue, perp, t_open)
    except Exception as e:  # noqa: BLE001 —— 失败开放并记录
        log.warning("voldom gate failed: %s", e)
        out = {"enabled": True, "block_long": False, "block_short": False, "fail_open": f"计算失败：{e}"}
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _btcgold_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 BTC × 黄金日收益相关闸门（默认关）：刷新 OKX 官方日 K 缓存（每 1 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_gk/_gb/_gx 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("btcgold_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = BGC.state(st, t_open)
    try:
        ks, bc, xc = BGC.series(fetch=False)
        out["_gk"], out["_gb"], out["_gx"] = ks, bc, xc
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _cfpb_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 CFPB 加密诈骗投诉量闸门（默认关）：刷新 CFPB 官方 API 缓存（每 12 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_fk/_fv 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("cfpb_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = CFG.state(st, t_open)
    try:
        fk, fv = CFG.series(fetch=False)
        out["_fk"], out["_fv"] = fk, fv
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _levtok_gate_state(cfg: dict, frames: dict) -> dict:
    """可选 Gate BTC 杠杆代币多空成交额比闸门（默认关）：刷新 Gate 官方日 K 缓存（每 1 小时，运行中自动），返回最近已收盘信号 K 线开盘时间上的状态。
    取不到 / 过旧时失败开放（不拦）并记日志。_ks/_lv/_sv 供本轮各币复用同一份数据（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("levtok_gate_enabled", False)):
        return {"enabled": False, "block_long": False, "block_short": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    out = LTG.state(st, t_open)
    try:
        ks, lv, sv = LTG.series(fetch=False)
        out["_ks"], out["_lv"], out["_sv"] = ks, lv, sv
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _cryptoeq_gate_state(cfg: dict, frames: dict, venue: str) -> dict:
    """可选加密股相对强弱闸门（默认关）：刷新 Nasdaq 官方缓存，BTC 用同交易所官方 BTCUSDT 现货 4h（20:00 UTC 收盘），
    返回最近已收盘信号 K 线开盘时间上的状态。取不到 / 过旧时失败开放（不拦）并记日志。_btc/_sk/_sv 供本轮各币复用（不进 API 输出）。"""
    st = cfg["strategy"]
    if not bool(st.get("cryptoeq_gate_enabled", False)):
        return {"enabled": False, "blocked": False}
    t_open = None
    try:
        for m in ("perp", "spot"):
            for df in (frames.get(m) or {}).values():
                if df is not None and len(df):
                    v = int(pd.Timestamp(df["open_time"].iloc[-1]).value // 1_000_000)
                    t_open = v if t_open is None else max(t_open, v)
    except Exception:  # noqa: BLE001
        t_open = None
    btc = None
    try:
        btc = mcache.candles(venue, "BTCUSDT", "4h", 400, market="spot")
    except Exception as e:  # noqa: BLE001
        log.warning("加密股闸门：BTCUSDT 现货 4h 取不到（失败开放）：%s", e)
    out = CRYPTOEQ.state(st, t_open, btc)
    try:
        sk, sv = CRYPTOEQ.series(CRYPTOEQ.gate_cfg(st)["symbol"], fetch=False)
        out["_btc"], out["_sk"], out["_sv"] = btc, sk, sv
    except Exception:  # noqa: BLE001
        pass
    if out.get("eval_open_ms"):
        out["eval_open"] = iso(pd.Timestamp(out["eval_open_ms"], unit="ms", tz="UTC").to_pydatetime())
    return out


def _btc_regime_state(cfg: dict) -> dict:
    """BTC 熊市体制过滤（与回测同口径）：最新已收盘 BTC 现货收盘 < SMA_N 时不新开多单。
    BTC K 线取不到时不拦（并返回错误文本），历史不足 N 根时同样不拦。"""
    st = cfg["strategy"]
    n = int(st.get("btc_regime_ma", 0) or 0)
    vk = int(st.get("btc_regime_vote_k", 0) or 0)
    sym = str(st.get("btc_regime_symbol") or "BTCUSDT").upper()  # 可选体制线来源币种（默认 BTCUSDT）
    if not n:
        return {"n": 0, "vote_k": 0, "blocked": False, "error": ""}
    need = max(regime_vote_lengths(n)) if vk > 0 else n
    try:
        df = mcache.candles(cfg["venue"], sym, st["interval"], need + 5, "spot")
        b = btc_regime_blocks_long(df["close"], n, vk)
        blocked = bool(b.iloc[-1]) if len(b) else False
        bs = False
        if st.get("direction_bias"):  # 体制方向偏置：BTC 高于 SMA_N × (1 + band) → 只做多（拦新开空）
            from .adaptive import bias_blocks_short
            x = bias_blocks_short(df["close"], n, float(st.get("direction_bias_band", 0.1) or 0.0))
            bs = bool(x.iloc[-1]) if len(x) else False
        from .adaptive import bias_label
        return {"n": n, "vote_k": vk, "symbol": sym, "blocked": blocked, "bias_block_short": bs,
                "bias": bias_label(blocked, bs) if st.get("direction_bias") else "both", "error": ""}
    except Exception as e:  # noqa: BLE001 —— 真实错误原样上报
        return {"n": n, "vote_k": vk, "symbol": sym, "blocked": False, "error": str(e)}


BARS_PER_YEAR_MS = 365 * 24 * 3600 * 1000


_COLD_SEED_CACHE: dict = {}


def cold_seed_tail(curve: list[float], own: list[float], lookback: int, book_equity: float) -> list[float]:
    """纯函数：回测逐根收盘权益 curve（最后一根 = 最近已收盘）→ 接在账本自己 own 前面的那一段。
    账本已覆盖最近 len(own) 根，所以取 curve 去掉最后 len(own) 根后的末尾 lookback + 1 − len(own) 根，
    按「最后一根 = 账本第一根权益（无自身历史时 = 当前权益）」缩放，使接缝处没有虚假收益。"""
    need = int(lookback) + 1 - len(own)
    base = [float(x) for x in (curve[:-len(own)] if own else curve)]
    if need <= 0 or not base or not base[-1] > 0:
        return []
    ref = float(own[0]) if own else float(book_equity)
    f = ref / base[-1]
    return [x * f for x in base[-need:]]


def cold_vol_seed(cfg: dict, own: list[float], lookback: int, bk) -> list[float]:
    """可选 strategy.port_vol_cold_seed（默认关闭；环境变量 QTW_PORT_VOL_COLD_SEED=1）：冷启动账本自身收盘权益不足
    lookback + 1 根时，组合波动率目标 k 恒为 1，而连续运行的回测 k ≈ 0.80（≈1.25× 风险/权重上限，见
    docs/coldstart_volk_seed_4h.md）。开启后用同代码连续回测（qtw/warmstart.backtest_state）的逐根收盘权益补足历史，
    只影响 k，不开仓、不写库。每根 K 线最多回测一次（内存缓存，失败也缓存到下一根，返回 [] 即 k 按原规则）。"""
    import json as _json
    import time as _time
    st = cfg["strategy"]
    ms = INTERVAL_MS[st["interval"]]
    key = (cfg.get("venue"), tuple(cfg.get("symbols") or []), _json.dumps(st, sort_keys=True, default=str),
           _json.dumps(cfg.get("risk"), sort_keys=True, default=str), int(_time.time() * 1000) // ms)
    curve = _COLD_SEED_CACHE.get(key)
    if curve is None:
        try:
            curve = list(WS.backtest_state({**cfg, "strategy": {**st, "port_vol_cold_seed": False}}).get("equity_curve") or [])
        except Exception as e:  # noqa: BLE001 —— 回测失败：本根不补历史（k 按原规则），下根重试
            log.warning("冷启动波动率历史补足失败：%s", e)
            curve = []
        _COLD_SEED_CACHE.clear()
        _COLD_SEED_CACHE[key] = curve
    try:
        eq = float(bk.equity())
    except Exception:  # noqa: BLE001
        eq = float(cfg["risk"].get("starting_equity_usdt", 1000) or 1000)
    return cold_seed_tail(curve, own, lookback, eq)


def vol_scaled_cfg(cfg: dict, bk) -> dict:
    """可选组合波动率目标（strategy.port_vol_target > 0 才生效，默认关闭）：
    用账本按 K 线周期分桶后的收盘权益，取最近 port_vol_lookback 根算 k = min(1, 目标/年化σ)，
    返回单笔风险上限、单币权重上限都 × k 的配置副本（总敞口上限不变；只缩不放）；
    历史不足 lookback+1 根时 k = 1，与回测一致。已缩放过的配置原样返回。
    热启动账本（qtw/warmstart.py）在自己的历史前面接上回测的逐根收盘权益（其它账本 seed 为空，不变）。"""
    if "_pv_k" in cfg:
        return cfg
    st, rk = cfg["strategy"], cfg["risk"]
    t = float(st.get("port_vol_target", 0) or 0)
    k = 1.0
    if t > 0:
        ms = INTERVAL_MS[st["interval"]]
        lb = int(st.get("port_vol_lookback", 180) or 180)
        hist = WS.seed_equity(bk) + bar_close_equity(bk.ledger(), ms)
        if st.get("port_vol_cold_seed") and len(hist) < lb + 1:
            hist = cold_vol_seed(cfg, hist, lb, bk) + hist  # 可选（默认关）：冷启动账本用同代码连续回测的收盘权益补足波动率历史
        k = port_vol_factor(hist, t, lb, BARS_PER_YEAR_MS / ms)
    out = {**cfg, "_pv_k": k, "_pv_base_risk": rk}
    if k < 1.0:
        out["risk"] = {**rk, "max_risk_per_trade": float(rk["max_risk_per_trade"]) * k,
                       "max_weight_per_name": float(rk["max_weight_per_name"]) * k}
    x = LV.exposure_mult(cfg)  # 可选「杠杆放大敞口」（默认关 = 1）：单笔风险 / 单币权重 / 总敞口 × 杠杆
    if x != 1.0:
        r0 = out["risk"]
        out["risk"] = {**r0, "max_risk_per_trade": float(r0["max_risk_per_trade"]) * x,
                       "max_weight_per_name": float(r0["max_weight_per_name"]) * x,
                       "max_gross_exposure": float(r0["max_gross_exposure"]) * x}
    out["_exposure_mult"] = x
    return out


def listed_symbols(cfg: dict, bk=None) -> list[str]:
    """标的池 ∪ 当前持仓：已移出池但仍持有的标的也要出现在信号列表里，并继续接受止损 / 信号离场。"""
    out = []
    for s in list(cfg.get("symbols") or []) + list((bk or book(cfg)).positions):
        if s and s not in out:
            out.append(s)
    return out


def apply_ls_parity(rows: list[dict], cap: float, eq: float, rk: dict, atr_mult: float) -> None:
    """可选动态多空风险平价 up（strategy.ls_parity_cap，0 / ≤1 = 关闭），与回测同口径：用本根已收盘合成信号，
    R_L = Σ_{信号=多} name_vol_mult、R_S = Σ_{信号=空} name_vol_mult（只算交易池内、有信号的币），两侧都非空时把较小一侧
    的单币乘数放大到较大一侧（≤ cap 倍，qtw.strategy.ls_parity_scales）。乘数写回 row["name_vol_mult"]，
    入场与调仓都读它；未持仓行的建议仓位按新乘数重算。关闭时不改任何字段。"""
    if not cap or cap <= 1:
        return
    live = [r for r in rows if r.get("in_universe") and not r.get("error") and r.get("signal") in (1, -1)
            and r.get("name_vol_mult") is not None]
    sig = {r["symbol"]: [int(r["signal"])] for r in live}
    if not sig:
        return
    nvm = {r["symbol"]: [float(r["name_vol_mult"])] for r in live}
    ls, ss = ls_parity_scales(sig, nvm, nvm, cap)
    k = {"long": float(ls[0]), "short": float(ss[0])}
    for r in live:
        f = k["long"] if r["signal"] == 1 else k["short"]
        r["ls_parity_scale"] = f
        if f == 1.0:
            continue
        r["name_vol_mult_base"] = r["name_vol_mult"]
        r["name_vol_mult"] = r["name_vol_mult"] * f
        if r.get("stop_source") == "suggested" and r.get("ref_price"):
            z = size(side=r["side"], equity=eq, price=r["ref_price"], atr=r["atr"], max_risk=rk["max_risk_per_trade"] * r["name_vol_mult"],
                     max_weight=rk["max_weight_per_name"] * r["name_vol_mult"], atr_mult=atr_mult)
            r.update({"target_notional_usdt": z.notional, "target_qty": z.qty, "target_weight": z.weight,
                      "risk_usdt": z.risk_usdt, "capped_by": z.capped_by})


def apply_es_tail(rows: list[dict], closes: dict, window: int, k: float, alpha: float, eq: float, rk: dict, atr_mult: float) -> None:
    """可选 ES NORM 尾部厚度单币乘子（strategy.name_es_w，0 = 关闭），与回测同口径（qtw.strategy.es_tail_mult）：交易池内有信号的币，
    按各自交易市场（row["market"]）在该市场所有有信号币之间归一，row["name_vol_mult"] × M_s（在 apply_ls_parity 之前）。
    closes：{"spot"/"perp": {symbol: 以开盘时间为索引的收盘价 Series}}；对齐后历史不足 window+1 根时该市场不改。未持仓行的建议仓位按新乘数重算。"""
    if not window or window < 2:
        return
    live = [r for r in rows if r.get("in_universe") and not r.get("error") and r.get("signal") in (1, -1) and r.get("name_vol_mult") is not None]
    for mk in ("spot", "perp"):
        mine = [r for r in live if r.get("market") == mk]
        cm = closes.get(mk) or {}
        if not mine or any(r["symbol"] not in cm for r in live):
            continue
        J = pd.DataFrame({r["symbol"]: cm[r["symbol"]] for r in live}).dropna()
        if len(J) < window + 1:
            continue
        J = J.iloc[-(window + 1):]
        n = len(J)
        M = es_tail_mult({r["symbol"]: np.full(n, int(r["signal"])) for r in live}, {s: J[s].to_numpy() for s in J}, window, k, alpha)
        for r in mine:
            f = float(M[r["symbol"]][-1])
            r["es_tail_mult"] = f
            r["name_vol_mult_pre_es"] = r["name_vol_mult"]
            r["name_vol_mult"] = r["name_vol_mult"] * f
            if r.get("stop_source") == "suggested" and r.get("ref_price"):
                z = size(side=r["side"], equity=eq, price=r["ref_price"], atr=r["atr"], max_risk=rk["max_risk_per_trade"] * r["name_vol_mult"],
                         max_weight=rk["max_weight_per_name"] * r["name_vol_mult"], atr_mult=atr_mult)
                r.update({"target_notional_usdt": z.notional, "target_qty": z.qty, "target_weight": z.weight,
                          "risk_usdt": z.risk_usdt, "capped_by": z.capped_by})


def apply_side_crowd(rows: list[dict], cap: float, mult: float, eq: float, rk: dict, atr_mult: float) -> None:
    """可选同侧拥挤上限（strategy.side_crowd_cap，0 = 关闭），与回测同口径（qtw.strategy.side_crowd_scales）：交易池内有信号的币里，
    某侧共有 n 个币时，该侧每币 row["name_vol_mult"] × mult·min(1, cap/n)（在 apply_hedge_pair 之后，乘数可叠加）。
    未持仓行的建议仓位按新乘数重算；关闭时不改任何字段。"""
    if not cap or cap <= 0:
        return
    live = [r for r in rows if r.get("in_universe") and not r.get("error") and r.get("signal") in (1, -1)
            and r.get("name_vol_mult") is not None]
    if not live:
        return
    ls, ss = side_crowd_scales({r["symbol"]: [int(r["signal"])] for r in live}, cap, mult)
    k = {1: float(ls[0]), -1: float(ss[0])}
    for r in live:
        f = k[int(r["signal"])]
        r["side_crowd_scale"] = f
        if f == 1.0:
            continue
        r["name_vol_mult_pre_crowd"] = r["name_vol_mult"]
        r["name_vol_mult"] = r["name_vol_mult"] * f
        if r.get("stop_source") == "suggested" and r.get("ref_price"):
            z = size(side=r["side"], equity=eq, price=r["ref_price"], atr=r["atr"], max_risk=rk["max_risk_per_trade"] * r["name_vol_mult"],
                     max_weight=rk["max_weight_per_name"] * r["name_vol_mult"], atr_mult=atr_mult)
            r.update({"target_notional_usdt": z.notional, "target_qty": z.qty, "target_weight": z.weight,
                      "risk_usdt": z.risk_usdt, "capped_by": z.capped_by})


def apply_hedge_pair(rows: list[dict], perp_close: dict, window: int, corr_min: float, mult: float, eq: float, rk: dict,
                     atr_mult: float) -> None:
    """可选多空对冲对乘数（strategy.hedge_pair_w，0 = 关闭），与回测同口径（qtw.strategy.hedge_pair_mask）：交易池内有信号的币里，
    若另一币持反向信号、且两币最近 window 根永续对数收益相关 ≥ corr_min，则该币 row["name_vol_mult"] × mult（在 apply_ls_parity 之后，
    乘数可叠加）。perp_close：{symbol: 以开盘时间为索引的永续收盘价 Series}，按开盘时间内连接对齐；未持仓行的建议仓位按新乘数重算。
    关闭、对齐后历史不足或不足两币时不改任何字段。"""
    if not window or window < 2 or mult == 1.0:
        return
    live = [r for r in rows if r.get("in_universe") and not r.get("error") and r.get("signal") in (1, -1)
            and r.get("name_vol_mult") is not None and r["symbol"] in perp_close]
    if len(live) < 2:
        return
    J = pd.DataFrame({r["symbol"]: perp_close[r["symbol"]] for r in live}).dropna()
    if len(J) < window + 1:
        return
    J = J.iloc[-(window + 1):]
    n = len(J)
    m = hedge_pair_mask({r["symbol"]: np.full(n, int(r["signal"])) for r in live}, {s: J[s].to_numpy() for s in J}, window, corr_min)
    for r in live:
        hit = bool(m[r["symbol"]][-1])
        r["hedge_pair"] = hit
        if not hit:
            continue
        r["name_vol_mult_pre_hedge"] = r["name_vol_mult"]
        r["name_vol_mult"] = r["name_vol_mult"] * mult
        if r.get("stop_source") == "suggested" and r.get("ref_price"):
            z = size(side=r["side"], equity=eq, price=r["ref_price"], atr=r["atr"], max_risk=rk["max_risk_per_trade"] * r["name_vol_mult"],
                     max_weight=rk["max_weight_per_name"] * r["name_vol_mult"], atr_mult=atr_mult)
            r.update({"target_notional_usdt": z.notional, "target_qty": z.qty, "target_weight": z.weight,
                      "risk_usdt": z.risk_usdt, "capped_by": z.capped_by})


def compute_signals(cfg: dict, with_quotes: bool = True) -> dict:
    from . import adaptive as AD
    cfg = AD.effective_cfg(cfg)  # 自动调参开启时覆盖最近一次 walk-forward 参数（不写回设置）
    cfg = vol_scaled_cfg(cfg, book(cfg))
    st, rk = cfg["strategy"], cfg["risk"]
    venue = cfg["venue"]
    need = max(st["lookback_bars"], st["slow_ma"] + st["atr_period"] + 5, int(st.get("trend_ma", 0) or 0) + 5,
               int(st.get("chop_n", 0) or 0) + 5)
    cn, cmax = int(st.get("chop_n", 0) or 0), float(st.get("chop_max", 50) or 50)
    en, ex = int(st.get("elder_short_gate_n", 0) or 0), float(st.get("elder_short_gate_x", 0) or 0)
    if en:
        need = max(need, 4 * en + 120)  # EMA / Wilder ATR 需要足够历史收敛，与长历史回测一致
    nv_t, nv_l = float(st.get("name_vol_target", 0) or 0), int(st.get("name_vol_lookback", 120) or 120)
    if nv_t > 0:
        need = max(need, nv_l + 5)  # 单币波动率封顶需要 lookback+1 根收盘
    if st.get("short_breaker_bars"):
        need = max(need, 400)  # 影子账本需要足够历史
    hp_w = int(st.get("hedge_pair_w", 0) or 0)
    if hp_w >= 2:
        need = max(need, hp_w + 5)
    as_mode = str(st.get("adaptive_size_mode", "off") or "off")
    if as_mode == "spread":
        need = max(need, 1005)  # 趋势强度相对 1000 根中位数（与回测一致）
    elif as_mode == "adx":
        need = max(need, 200)
    if bool(st.get("voldom_gate_enabled", False)):
        need = max(need, VDG.need_bars(st))  # 主流币成交额主导度闸门：n 根求和 + window 根分位
    if bool(st.get("volfb_gate_enabled", False)):
        need = max(need, FBG.need_bars(st))  # 波动反馈闸门：W 根相关 + window 根分位 + 2 天收益窗口
    if int(st.get("name_es_w", 0) or 0) >= 2:
        need = max(need, int(st["name_es_w"]) + 5)  # ES 尾部厚度需要 W+1 根对齐收盘  # 对冲对乘数需要 W+1 根对齐的永续收盘
    bk = book(cfg)
    syms = listed_symbols(cfg, bk)
    frames, errs = mcache.many(venue, syms, st["interval"], need)
    sb = _short_breaker_state(frames, cfg)
    rg = _btc_regime_state(cfg)
    lg = _lending_gate_state(cfg, frames)
    cg = _custody_gate_state(cfg, frames)
    ce = _cryptoeq_gate_state(cfg, frames, venue)
    ug = _usd_gate_state(cfg, frames)
    cpg = _cp_gate_state(cfg, frames)
    mg = _mof_gate_state(cfg, frames)
    bgs = _backstop_gate_state(cfg, frames)
    ltg = _levtok_gate_state(cfg, frames)
    bgc = _btcgold_gate_state(cfg, frames)
    cfg_g = _cfpb_gate_state(cfg, frames)
    vdg = _voldom_gate_state(cfg, frames, venue)
    gv_k = int(st.get("gate_vote_k", 0) or 0)
    mv_on = bool(st.get("macro_vote_enabled", False))  # 宏观闸门分方向投票（与回测同口径）
    mv_kl, mv_ks = int(st.get("macro_vote_kl", 2) or 0), int(st.get("macro_vote_ks", 2) or 0)
    eq = bk.equity()
    step = pd.Timedelta(milliseconds=INTERVAL_MS[st["interval"]])
    rows = []
    universe = set(cfg.get("symbols") or [])
    for sym in syms:
        ind = {}
        for m in ("spot", "perp"):
            df = frames.get(m, {}).get(sym)
            if df is not None and len(df) >= st["slow_ma"] + 1:
                ind[m] = indicators(df, st["fast_ma"], st["slow_ma"], st["atr_period"], st.get("confirm_bars", 1), st.get("trend_ma", 0), cn, en)
                ind[m].attrs.update(df.attrs)
        if not ind:
            pos = bk.positions.get(sym)
            err = "；".join(v for k, v in errs.items() if k.startswith(sym + ":")) or "K 线不足"
            if pos:
                rows.append(_held_row_without_signal(pos, eq, err, in_universe=sym in universe, halted=sym in bk.halts))
            else:
                rows.append({"symbol": sym, "error": err, "in_universe": sym in universe})
            continue
        ssig = int(ind["spot"]["signal"].iloc[-1]) if "spot" in ind else 0
        psig = int(ind["perp"]["signal"].iloc[-1]) if "perp" in ind else 0
        sig = int(combine([ssig], [psig])[0])
        side, mkt = side_of(sig), LV.market_for(sig, cfg)  # perp_both：多空都在永续；spot_perp：多现货、空永续
        use = mkt if mkt in ind else ("spot" if "spot" in ind else "perp")
        src = ind[use]
        last = src.iloc[-1]
        # 合成信号序列（两市场按开盘时间对齐）→ 信号起始时间
        # 慢均线预热段（含确认根数）信号恒为 0：预热结束处的 0 → ±1 不是真实交叉。只在两市场都已就绪的行里找信号起点，
        # 否则当前信号段早于取数窗口时「信号起点」会随窗口滑动（约 need − slow_ma 根后越过止损时间），
        # block_active 据此误判「止损后出现过不同信号」而提前解锁、同向再入场；回测只在信号真正变化时解锁。
        cb = max(1, int(st.get("confirm_bars", 1) or 1))
        for m in ind:
            ind[m]["_ready"] = ind[m]["sma_slow"].notna().astype(int).rolling(cb, min_periods=cb).sum().eq(cb)
        if "spot" in ind and "perp" in ind:
            j = ind["spot"][["open_time", "close_time", "signal", "_ready"]].merge(
                ind["perp"][["open_time", "signal", "_ready"]], on="open_time", suffixes=("_s", "_p"))
            j["signal"] = combine(j["signal_s"], j["signal_p"])
            j = j[j["_ready_s"] & j["_ready_p"]]
        else:
            j = src[["open_time", "close_time", "signal", "_ready"]].copy()
            if "perp" not in ind:
                j["signal"] = combine(j["signal"], [0] * len(j))
            else:
                j["signal"] = combine([0] * len(j), j["signal"])
            j = j[j["_ready"]]
        cross = last_cross(j)
        prev_sig = None  # 上一段信号（当前信号段开始前的方向），供信号变化日志使用
        if cross is not None:
            hit = j.index[j["close_time"].eq(cross)]
            if len(hit):
                at = j.index.get_loc(hit[-1])
                prev_sig = int(j["signal"].iloc[at - 1]) if at > 0 else None
        as_of = last["close_time"]
        warn = [f"{m} 数据不可用：{errs.get(f'{sym}:{m}', 'K 线不足')}" for m in ("spot", "perp") if m not in ind]
        if "spot" in ind and "perp" in ind and ind["spot"]["close_time"].iloc[-1] != ind["perp"]["close_time"].iloc[-1]:
            warn.append("现货与永续最新收盘 K 线时间不一致")
        row = {
            "symbol": sym, "rule_id": st["rule_id"], "signal": sig, "advice": ADVICE[sig], "side": side,
            "market": mkt, "market_cn": MARKET_CN[mkt], "signal_market": use,
            "spot_signal": ssig, "perp_signal": psig, "conflict": bool(ssig == 1 and psig == -1),
            "bar_close": float(last["close"]),
            "sma_fast": float(last["sma_fast"]), "sma_slow": float(last["sma_slow"]), "atr": float(last["atr"]),
            "spot_close": float(ind["spot"]["close"].iloc[-1]) if "spot" in ind else None,
            "perp_close": float(ind["perp"]["close"].iloc[-1]) if "perp" in ind else None,
            "as_of": iso(as_of.to_pydatetime()), "as_of_la": la(as_of.to_pydatetime()),
            "as_of_sh": sh(as_of.to_pydatetime()),
            "signal_since": iso(cross.to_pydatetime()) if cross is not None else "",
            "prev_run_close": iso((cross - step).to_pydatetime()) if cross is not None else "",
            "next_check": iso((as_of + step).to_pydatetime()), "next_check_la": la((as_of + step).to_pydatetime()),
            "next_check_sh": sh((as_of + step).to_pydatetime()),
            "venue": venue, "data_source": src.attrs.get("data_source", ""), "source_host": src.attrs.get("source_host", ""),
            "fetched_at": src.attrs.get("fetched_at", ""), "candle_cache": src.attrs.get("cache", ""),
            "error": "", "warning": "；".join(warn), "prev_signal": prev_sig,
        }
        px, kind = float(last["close"]), "bar_close"
        if with_quotes and mkt != "-":
            try:
                px, kind, q = _quote(venue, sym, mkt)
                row.update(ref_price_time=iso(q.ts), ref_price_source=q.data_source, ref_price_host=q.source_host)
            except MarketDataError as e:
                row["error"] = f"报价失败：{e}"
        row["ref_price"], row["ref_price_kind"] = px, kind
        pos = bk.positions.get(sym)
        # 单币波动率封顶：用信号所在市场（多=现货、空=永续）最近已收盘 K 线算 m，与回测第 i 根用 m_{i-1} 一致
        nvm = float(name_vol_mult(src["close"].to_numpy(), nv_t, nv_l, BARS_PER_YEAR_MS / INTERVAL_MS[st["interval"]])[-1]) if nv_t > 0 else 1.0
        if as_mode != "off":  # 趋势强度仓位乘子：与回测同一函数，乘积封顶 max(原乘子, 1)，5% / 20% 上限不破
            tsm = float(AD.trend_size_mult(src, as_mode, float(st.get("adaptive_size_lo", 0.5)), float(st.get("adaptive_size_hi", 1.0)))[-1])
            row["trend_size_mult"] = tsm
            nvm = float(AD.combine_mult([nvm], [tsm])[0])
        row["name_vol_mult"] = nvm
        z = size(side=side, equity=eq, price=px, atr=row["atr"], max_risk=rk["max_risk_per_trade"] * nvm,
                 max_weight=rk["max_weight_per_name"] * nvm, atr_mult=st["atr_stop_mult"])
        row.update({"target_notional_usdt": z.notional, "target_qty": z.qty, "target_weight": z.weight,
                    "stop_price": z.stop_price, "stop_pct": z.stop_pct, "risk_usdt": z.risk_usdt, "capped_by": z.capped_by})
        blocked = block_active(bk, sym, row, bool(st.get("_fast_exit_research")))
        tl = int(st.get("trend_ma", 0) or 0)
        tma = float(last["trend_ma"]) if tl else float("nan")
        tok = trend_ok(sig, float(last["close"]), tma, tl)
        row.update({"trend_ma": tma if tl else None, "trend_ok": bool(tok)})
        if cn:
            cv = float(last["chop"])
            row["chop"] = cv if cv == cv else None
            if sig != 0 and not chop_ok(cv, cn, cmax):
                row["chop_ok"] = False
        if en:
            ev = float(ind["spot"]["elder_bull"].iloc[-1]) if "spot" in ind else float("nan")
            row["elder_bull"] = ev if ev == ev else None
            if sig < 0 and not elder_short_ok(ev, en, ex):
                row["elder_ok"] = False
        if lg["enabled"]:
            # 可选 USDT 借贷利率闸门（与回测同一函数 lending.block_mask）：按本币信号 K 线开盘时间判定，只拦新开多
            lb, lz = LENDING.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], lg.get("_ts"), lg.get("_rv"))
            row["lending_z"] = float(lz[0]) if lz[0] == lz[0] else None
            row["lending_block_long"] = bool(lb[0])
            if not mv_on and sig > 0 and bool(lb[0]):
                row["lending_ok"] = False
        if cg["enabled"]:
            # 可选 H.4.1 外国官方托管美债闸门（与回测同一函数 custody.block_mask）：按本币信号 K 线开盘时间判定，只拦新开多
            cb, cz = CUSTODY.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], cg.get("_ob"), cg.get("_vs"))
            row["custody_z"] = float(cz[0]) if cz[0] == cz[0] else None
            row["custody_block_long"] = bool(cb[0])
            if not mv_on and sig > 0 and bool(cb[0]):
                row["custody_ok"] = False
        if ce["enabled"]:
            # 可选加密股相对强弱闸门（与回测同一函数 cryptoeq.block_mask）：按本币信号 K 线开盘时间判定，只拦新开多
            eb, ec = CRYPTOEQ.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], ce.get("_btc"),
                                         (ce["_sk"], ce["_sv"]) if ce.get("_sk") is not None else None)
            row["cryptoeq_chg"] = float(ec[0]) if ec[0] == ec[0] else None
            row["cryptoeq_block_long"] = bool(eb[0])
            if not mv_on and sig > 0 and bool(eb[0]):
                row["cryptoeq_ok"] = False
        if ug["enabled"]:
            # 可选美元广义指数做空闸门（与回测同一函数 usd_gate.block_mask）：按本币信号 K 线开盘时间判定，只拦新开空
            ub, ud = USDG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], ug.get("_ob"), ug.get("_vs"))
            row["usd_diff"] = float(ud[0]) if ud[0] == ud[0] else None
            row["usd_block_short"] = bool(ub[0])
            if not mv_on and sig < 0 and bool(ub[0]):
                row["usd_ok"] = False
        if cpg["enabled"]:
            # 可选 H.15 商业票据融资利差闸门（与回测同一函数 cp_gate.block_mask）：按本币信号 K 线开盘时间判定，只拦新开多
            pb, pd_ = CPG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], cpg.get("_ob"), cpg.get("_vs"))
            row["cp_diff"] = float(pd_[0]) if pd_[0] == pd_[0] else None
            row["cp_block_long"] = bool(pb[0])
            if not mv_on and sig > 0 and bool(pb[0]):
                row["cp_ok"] = False
        if mg["enabled"]:
            # 可选 MoF 周度居民外债净买闸门（与回测同一函数 mof_gate.block_mask）：按本币信号 K 线开盘时间判定，flag=1 拦新开空、flag=0 拦新开多
            mbl, mbs, mf = MOFG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], mg.get("_ob"), mg.get("_vs"))
            row["mof_flag"] = int(mf[0]) if mf[0] == mf[0] else None
            row["mof_block_long"], row["mof_block_short"] = bool(mbl[0]), bool(mbs[0])
            if not mv_on and (sig > 0 and bool(mbl[0])) or (sig < 0 and bool(mbs[0])):
                row["mof_ok"] = False
        if bgs["enabled"]:
            # 可选美联储一级信贷闸门（与回测同一函数 backstop_gate.block_mask）：flag=1（借款高于 13 周均线）拦新开多、flag=0 拦新开空
            bbl, bbs, bf = BSG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], bgs.get("_ob"), bgs.get("_vs"))
            row["backstop_flag"] = int(bf[0]) if bf[0] == bf[0] else None
            row["backstop_block_long"], row["backstop_block_short"] = bool(bbl[0]), bool(bbs[0])
            if not mv_on and (sig > 0 and bool(bbl[0])) or (sig < 0 and bool(bbs[0])):
                row["backstop_ok"] = False
        if ltg["enabled"]:
            # 可选 Gate BTC 杠杆代币多空比闸门（与回测同一函数 levtok_gate.block_mask）：flag=1（7 日 3L/3S 比高于 90 日均线）拦新开空、flag=0 拦新开多
            lbl, lbs, lf = LTG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], ltg.get("_ks"), ltg.get("_lv"), ltg.get("_sv"))
            row["levtok_flag"] = int(lf[0]) if lf[0] == lf[0] else None
            row["levtok_block_long"], row["levtok_block_short"] = bool(lbl[0]), bool(lbs[0])
            if not gv_k and ((sig > 0 and bool(lbl[0])) or (sig < 0 and bool(lbs[0]))):
                row["levtok_ok"] = False
        if bgc["enabled"]:
            # 可选 BTC × 黄金相关闸门（与回测同一函数 btcgold_gate.block_mask）：flag=1（rho90 高于其 90 日均线）拦新开空，从不拦多
            gbl, gbs, gf = BGC.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], bgc.get("_gk"), bgc.get("_gb"), bgc.get("_gx"))
            row["btcgold_flag"] = int(gf[0]) if gf[0] == gf[0] else None
            row["btcgold_block_short"] = bool(gbs[0])
            if sig < 0 and bool(gbs[0]):
                row["btcgold_ok"] = False
        if cfg_g["enabled"]:
            # 可选 CFPB 加密诈骗投诉闸门（与回测同一函数 cfpb_gate.block_mask）：flag=1（28 日投诉和高于 90 日均值）拦新开多、flag=0 拦新开空
            fbl_, fbs_, ff_ = CFG.block_mask(st, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], cfg_g.get("_fk"), cfg_g.get("_fv"))
            row["cfpb_flag"] = int(ff_[0]) if ff_[0] == ff_[0] else None
            row["cfpb_block_long"], row["cfpb_block_short"] = bool(fbl_[0]), bool(fbs_[0])
            if (sig > 0 and bool(fbl_[0])) or (sig < 0 and bool(fbs_[0])):
                row["cfpb_ok"] = False
        if vdg["enabled"]:
            # 可选主流币成交额主导度闸门（与回测同一函数 voldom_gate.block_mask）：BTC+ETH 成交额占比分位 ≤ 1−q 拦新开多、≥ q 拦新开空
            vbl, vbs, vp = VDG.block_mask(st, venue, [int(pd.Timestamp(last["open_time"]).value // 1_000_000)], frames.get("perp") or {})
            row["voldom_pct"] = round(float(vp[0]), 4) if vp[0] == vp[0] else None
            row["voldom_block_long"], row["voldom_block_short"] = bool(vbl[0]), bool(vbs[0])
            if not gv_k and ((sig > 0 and bool(vbl[0])) or (sig < 0 and bool(vbs[0]))):
                row["voldom_ok"] = False
        if bool(st.get("volfb_gate_enabled", False)):
            # 可选波动反馈（杠杆效应）方向闸门（与回测同一函数 volfb_gate.block_mask）：本币 rho 分位 ≤ q 拦新开多、≥ 1−q 拦新开空
            try:
                fbs = FBG.state(st, (frames.get("perp") or {}).get(sym), int(pd.Timestamp(last["open_time"]).value // 1_000_000))
            except Exception as e:  # noqa: BLE001 —— 失败开放并记录
                log.warning("volfb gate failed %s: %s", sym, e)
                fbs = {"enabled": True, "block_long": False, "block_short": False, "pct": None, "rho": None, "fail_open": f"计算失败：{e}"}
            row["volfb_rho"], row["volfb_pct"] = fbs.get("rho"), fbs.get("pct")
            row["volfb_block_long"], row["volfb_block_short"] = bool(fbs.get("block_long")), bool(fbs.get("block_short"))
            if fbs.get("fail_open"):
                row["volfb_fail_open"] = fbs["fail_open"]
            if not gv_k and ((sig > 0 and row["volfb_block_long"]) or (sig < 0 and row["volfb_block_short"])):
                row["volfb_ok"] = False
        if mv_on and sig != 0:
            # 可选宏观闸门分方向投票（与回测同口径）：已开启的宏观闸门同方向拦的票数 ≥ k（0 = 该方向不拦）才拦新开仓
            _side = "long" if sig > 0 else "short"
            _mvk = mv_kl if sig > 0 else mv_ks
            _mvotes = [g for g in ("lending", "custody", "cryptoeq", "usd", "mof", "cp", "backstop") if row.get(f"{g}_block_{_side}")]
            row["macrovote_votes"] = len(_mvotes)
            row["macrovote_by"] = ",".join(_mvotes)
            if _mvk > 0 and len(_mvotes) >= _mvk:
                row["macrovote_ok"] = False
        if gv_k and sig != 0:
            # 可选三闸门投票（与回测同口径）：已开启的 levtok / voldom / volfb 同方向拦的票数 ≥ k 才拦新开仓
            _side = "long" if sig > 0 else "short"
            _votes = [g for g in ("levtok", "voldom", "volfb") if row.get(f"{g}_block_{_side}")]
            row["gatevote_votes"] = len(_votes)
            row["gatevote_by"] = ",".join(_votes)
            if len(_votes) >= gv_k:
                row["gatevote_ok"] = False
        if rg["n"]:
            row["btc_regime_block_long"] = bool(rg["blocked"])
            if sig > 0 and rg["blocked"]:
                row["regime_ok"] = False
            row["direction_bias"] = rg.get("bias", "both")
            if sig < 0 and rg.get("bias_block_short"):
                row["bias_ok"] = False
        row["suggested_stop_price"] = z.stop_price
        row["in_universe"] = sym in universe
        row["halted"] = sym in bk.halts
        if pos:
            # 已有持仓：始终展示账本里按入场价计算的真实止损（不是按现价重算的建议止损）
            entry = f"持有中：{pos.entry_time} 以 {pos.entry_price:g} 入场"
            exit_ = f"出现反向/归零信号（下次收盘检查 {row['next_check_sh']}）或价格触及止损 {pos.stop_price:g} 时离场"
            row["stop_price"] = pos.stop_price
            row["stop_source"] = "position"
            row["position_entry"] = pos.entry_price
            row["stop_side"] = pos.side
            if pos.side != side:
                state = "exit_pending"
                exit_ = f"信号已转为{ADVICE[sig]}，等待离场；持仓止损仍为 {pos.stop_price:g}（按入场价）"
            elif row["halted"]:
                state = "halted"
            elif not row["in_universe"]:
                state = "held_outside"
            else:
                state = "holding"
        elif sig == 0:
            entry, exit_, state = "无信号，保持空仓", "—", "flat"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif blocked:
            entry = "已离场（止损 / 止盈 / 手动平仓），观望中：等待信号方向改变后再入场"
            exit_, state = "—", "blocked"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif sig < 0 and sb["blocked_now"]:
            entry = f"空头熔断中：最近 {sb['bars']} 根 K 线影子空单合计 {sb['trailing_pnl']:+.2f} USDT，暂不新开空单（转正后恢复）"
            exit_, state = "—", "short_paused"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif sig > 0 and row.get("regime_ok") is False:
            entry = f"BTC 熊市过滤中：BTC 现货收盘低于 SMA{rg['n']}，暂不新开多单（BTC 站回均线后恢复；已有持仓不受影响）"
            exit_, state = "—", "regime_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif sig > 0 and row.get("lending_ok") is False:
            entry = f"USDT 借贷利率闸门：OKX USDT 借贷利率 {lg.get('rate')} 的 {lg['window_days']} 天 z = {row.get('lending_z'):.2f} > {lg['z_max']:g}，暂不新开多单（回落后恢复；已有持仓与空单不受影响）"
            exit_, state = "—", "lending_wait"
        elif sig > 0 and row.get("custody_ok") is False:
            entry = f"外国官方托管美债闸门：H.4.1 {cg.get('series')} {cg['h']} 周变化 z = {row.get('custody_z'):.2f} < −{cg['k']:g}（外国官方抛售美债），暂不新开多单（回升后恢复；已有持仓与空单不受影响）"
            exit_, state = "—", "custody_wait"
        elif sig > 0 and row.get("cryptoeq_ok") is False:
            entry = f"加密股相对强弱闸门：ln({ce.get('symbol')}/BTC) 近 {ce['n']} 个交易日变化 = {row.get('cryptoeq_chg'):+.3f} ≤ 0（美股资金减配加密），暂不新开多单（转正后恢复；已有持仓与空单不受影响）"
            exit_, state = "—", "cryptoeq_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif sig > 0 and row.get("cp_ok") is False:
            entry = f"商业票据融资利差闸门：FRED DCPF3M−DTB3 利差 {cpg.get('spread')}pp（观测 {cpg.get('obs_date')}，下一工作日 +1 天已知）的 5 观测均值 {cpg.get('x')} 高于 {cpg['n']} 观测均线 {cpg.get('ma')}（差 {row.get('cp_diff'):+.4f}，短端美元融资压力上升），暂不新开多单（回落后恢复；已有持仓与空单不受影响）"
            exit_, state = "—", "cp_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("mof_ok") is False:
            entry = (f"日本财务省居民外债净买闸门：最新已知周（周末 {mg.get('week_end')}）13 周和 {mg.get('s')} 亿日元"
                     + (" ≤ " if sig > 0 else " > ") + f"26 周均值 {mg.get('ma')}"
                     + ("（资金回流 = risk-off），暂不新开多单" if sig > 0 else "（外流加速 = risk-on），暂不新开空单")
                     + "（状态翻转后恢复；已有持仓不受影响）")
            exit_, state = "—", "mof_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("backstop_ok") is False:
            entry = (f"美联储一级信贷闸门：最新已知周（周三 {bgs.get('wed')}）一级信贷 {bgs.get('x')} 百万美元"
                     + (" > " if sig > 0 else " ≤ ") + f"{bgs.get('trend_n')} 周均线 {bgs.get('ma')}"
                     + ("（银行融资压力上升 = risk-off），暂不新开多单" if sig > 0 else "（融资压力回落 = risk-on），暂不新开空单")
                     + "（状态翻转后恢复；已有持仓不受影响）")
            exit_, state = "—", "backstop_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("macrovote_ok") is False:
            entry = (f"宏观闸门投票：{row.get('macrovote_by')} 共 {row.get('macrovote_votes')} 票 ≥ {mv_kl if sig > 0 else mv_ks}，"
                     + ("暂不新开多单" if sig > 0 else "暂不新开空单") + "（票数回落后恢复；已有持仓不受影响）")
            exit_, state = "—", "macrovote_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("gatevote_ok") is False:
            entry = (f"市场结构闸门投票：{row.get('gatevote_by')} 共 {row.get('gatevote_votes')} 票 ≥ {gv_k}，"
                     + ("暂不新开多单" if sig > 0 else "暂不新开空单") + "（票数回落后恢复；已有持仓不受影响）")
            exit_, state = "—", "gatevote_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("voldom_ok") is False:
            entry = (f"主流币成交额主导度闸门：BTC+ETH 占 7 币永续成交额（近 {vdg.get('n')} 根）{vdg.get('share')}，180 天分位 {row.get('voldom_pct')}"
                     + (f" ≤ {1 - vdg.get('q', 0.8):.2f}（山寨投机过热），暂不新开多单" if sig > 0 else f" ≥ {vdg.get('q', 0.8):.2f}（资金挤回主流币 = 去杠杆），暂不新开空单")
                     + "（分位回到中间后恢复；已有持仓不受影响）")
            exit_, state = "—", "voldom_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("volfb_ok") is False:
            q_ = float(st.get("volfb_gate_q", 0.2) or 0.2)
            entry = (f"波动反馈闸门：本币近 {st.get('volfb_gate_w', 90)} 根「前一天收益 vs 随后一天波动」相关 {row.get('volfb_rho')}，90 天分位 {row.get('volfb_pct')}"
                     + (f" ≤ {q_:.2f}（下跌放波动 = 上行脆弱），暂不新开多单" if sig > 0 else f" ≥ {1 - q_:.2f}（上涨放波动 = 轧空风险），暂不新开空单")
                     + "（分位回到中间后恢复；已有持仓不受影响）")
            exit_, state = "—", "volfb_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("cfpb_ok") is False:
            entry = (f"CFPB 加密诈骗投诉闸门：最新已知日（{cfg_g.get('day')}）{cfg_g.get('window')} 日 Virtual currency 诈骗投诉 {cfg_g.get('s')}"
                     + (" > " if sig > 0 else " ≤ ") + f"{cfg_g.get('trend_n')} 日均值 {cfg_g.get('ma')}"
                     + ("（散户受骗潮 = risk-off），暂不新开多单" if sig > 0 else "（受骗潮消退 = risk-on），暂不新开空单")
                     + "（状态翻转后恢复；已有持仓不受影响）")
            exit_, state = "—", "cfpb_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("btcgold_ok") is False:
            entry = (f"BTC-黄金相关闸门：最新已知日（{bgc.get('day')}）BTC 与 XAUT 日收益 {bgc.get('corr_w')} 日相关 {bgc.get('rho')}"
                     f" > {bgc.get('trend_n')} 日均线 {bgc.get('ma')}（数字黄金叙事加强），暂不新开空单（相关回落到均线下后恢复；已有持仓与多单不受影响）")
            exit_, state = "—", "btcgold_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("levtok_ok") is False:
            entry = (f"Gate BTC 杠杆代币闸门：最新已知日（{ltg.get('day')}）ln(7 日 BTC3L/BTC3S 成交额) {ltg.get('x')}"
                     + (" ≤ " if sig > 0 else " > ") + f"{ltg.get('trend_n')} 日均线 {ltg.get('ma')}"
                     + ("（散户杠杆偏空，不确认上涨），暂不新开多单" if sig > 0 else "（散户杠杆偏多，不确认下跌），暂不新开空单")
                     + "（状态翻转后恢复；已有持仓不受影响）")
            exit_, state = "—", "levtok_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif sig < 0 and row.get("usd_ok") is False:
            entry = f"美元广义指数做空闸门：FRED DTWEXBGS {ug.get('value')}（观测 {ug.get('obs_date')}，+{ug['lag_days']:g} 天已知）≤ {ug['n']} 个观测均值 {ug.get('ma')}（差 {row.get('usd_diff'):+.4f}，美元走弱），暂不新开空单（美元站回均线后恢复；已有持仓与多单不受影响）"
            exit_, state = "—", "usd_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("bias_ok") is False:
            entry = f"体制方向偏置：BTC 收盘高于 SMA{rg['n']} × (1 + {float(st.get('direction_bias_band', 0.1)):g})，只做多，暂不新开空（回落后恢复；已有持仓不受影响）"
            exit_, state = "—", "bias_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("chop_ok") is False:
            cv = row.get("chop")
            entry = f"震荡指数闸门：CHOP{cn} = {cv:.1f} > {cmax:g}（震荡市），暂不新开 / 反手开仓（CHOP 回落后恢复；已有持仓不受影响）" if cv is not None else f"震荡指数 CHOP{cn} 尚未形成，暂不新开仓"
            exit_, state = "—", "chop_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif row.get("elder_ok") is False:
            entry = f"Elder-Ray 空头闸门：现货牛力 {row['elder_bull']:.2f} < −{ex:g} ATR（整根 K 线低于 EMA{en}，空头过度延伸），暂不新开 / 反手开空（回到阈值内后恢复；已有持仓不受影响）"
            exit_, state = "—", "elder_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        elif not tok:
            where = "下方" if sig > 0 else "上方"
            entry = f"信号有效，但收盘价在 SMA{tl} 趋势线{where}（趋势线 {tma:.6g}）：暂不开新仓"
            exit_, state = "—", "trend_wait"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        else:
            entry = f"信号自 {row['signal_since'] or '数据起点'} 生效 → 下一个执行周期按最新{('现货价' if mkt == 'spot' else '标记价')}入场"
            exit_ = f"止损 {z.stop_price:.6g}（{st['atr_stop_mult']}×ATR）；或收盘出现反向交叉时离场"
            state = "entry_pending"
            row["stop_source"] = "suggested"
            row["stop_side"] = side
        row.update({"entry_timing": entry, "exit_timing": exit_, "state": state,
                    "position_side": pos.side if pos else "flat"})
        rows.append(row)
    es_w = int(st.get("name_es_w", 0) or 0)
    if es_w >= 2:
        cl = {m: {s: df.set_index("open_time")["close"].astype(float) for s, df in (frames.get(m) or {}).items() if df is not None and len(df)} for m in ("spot", "perp")}
        apply_es_tail(rows, cl, es_w, float(st.get("name_es_k", 2.0)), float(st.get("name_es_alpha", 0.05)), eq, rk, st["atr_stop_mult"])
    apply_ls_parity(rows, float(st.get("ls_parity_cap", 0) or 0), eq, rk, st["atr_stop_mult"])
    if hp_w >= 2:
        pc = {s: df.set_index("open_time")["close"].astype(float) for s, df in (frames.get("perp") or {}).items() if df is not None and len(df)}
        apply_hedge_pair(rows, pc, hp_w, float(st.get("hedge_pair_c", 0.5)), float(st.get("hedge_pair_h", 1.5)), eq, rk, st["atr_stop_mult"])
    apply_side_crowd(rows, float(st.get("side_crowd_cap", 0) or 0), float(st.get("side_crowd_mult", 1.25) or 1.25), eq, rk, st["atr_stop_mult"])
    # 待入场标的：按剩余总敞口等比缩放后的建议仓位
    pend = {r["symbol"]: r for r in rows if r.get("state") == "entry_pending"}
    alloc = scale_to_room({s: r["target_notional_usdt"] for s, r in pend.items()},
                          eq * rk["max_gross_exposure"] - bk.gross(), bk.fee)
    for s, r in pend.items():
        if alloc[s] < r["target_notional_usdt"] - 1e-9:
            r["capped_by"] = "gross"
        r["target_notional_usdt"] = alloc[s]
        r["target_qty"] = alloc[s] / r["ref_price"] if r["ref_price"] else 0
        r["target_weight"] = alloc[s] / eq if eq else 0
        r["risk_usdt"] = alloc[s] * r["stop_pct"]
    led = bk.ledger()
    for r in rows:  # 已持仓的显示实际仓位，并用开仓数据回填真正收紧仓位的约束
        p = bk.positions.get(r["symbol"])
        if p and r.get("state") in ("holding", "exit_pending", "held_outside", "halted"):
            r["target_notional_usdt"] = abs(p.qty * p.mark_price)
            r["target_qty"] = p.qty
            r["target_weight"] = r["target_notional_usdt"] / eq if eq else 0
            r["risk_usdt"] = abs(p.qty * (p.stop_price - p.mark_price)) if p.direction * (p.mark_price - p.stop_price) > 0 else 0.0
            r["capped_by"] = cap_at_entry(
                entry_notional=p.notional_entry, entry_price=p.entry_price, stop_price=p.stop_price,
                entry_equity=_equity_near(led, p.entry_time, bk.starting),
                max_risk=cfg["_pv_base_risk"]["max_risk_per_trade"], max_weight=cfg["_pv_base_risk"]["max_weight_per_name"])
    _annotate_qty_tp(cfg, bk, rows)
    return {"generated_at": iso(utcnow()), "generated_at_la": la(utcnow()), "generated_at_sh": sh(utcnow()),
            "venue": venue, "equity": eq, "short_breaker": sb, "btc_regime": rg,
            "lending_gate": {k: v for k, v in lg.items() if not k.startswith("_")}, "port_vol_k": cfg["_pv_k"],
            "custody_gate": {k: v for k, v in cg.items() if not k.startswith("_")},
            "cryptoeq_gate": {k: v for k, v in ce.items() if not k.startswith("_")},
            "usd_gate": {k: v for k, v in ug.items() if not k.startswith("_")},
            "cp_gate": {k: v for k, v in cpg.items() if not k.startswith("_")},
            "mof_gate": {k: v for k, v in mg.items() if not k.startswith("_")},
            "backstop_gate": {k: v for k, v in bgs.items() if not k.startswith("_")},
            "levtok_gate": {k: v for k, v in ltg.items() if not k.startswith("_")},
            "btcgold_gate": {k: v for k, v in bgc.items() if not k.startswith("_")},
            "cfpb_gate": {k: v for k, v in cfg_g.items() if not k.startswith("_")},
            "voldom_gate": {k: v for k, v in vdg.items() if not k.startswith("_")},
            "adaptive": cfg.get("_adaptive"),
            "rows": rows, "errors": errs}


def _annotate_qty_tp(cfg: dict, bk, rows: list[dict]) -> None:
    """每行补充：按官方精度取整后的下单数量（币 / 张）、分批止盈价、保本状态与信号离场条件（白话）。"""
    from . import lots
    from .backtest import partial_tp_target
    st = cfg["strategy"]
    k, frac = float(st.get("tp_partial_r", 2.0) or 2.0), float(st.get("tp_frac", 0.5) or 0.5)
    eq = bk.equity()
    for r in rows:
        if r.get("error"):
            continue
        p = bk.positions.get(r["symbol"])
        side = p.side if p else r.get("side")
        mkt = p.market if p else (r.get("market") if r.get("market") not in (None, "-") else None)
        r["exit_rule_cn"] = exit_rule_cn(side or "flat", st)
        r.update(tp_enabled=bool(st.get("tp_partial")), tp_r=k, tp_frac=frac, tp_breakeven=bool(st.get("tp_breakeven")),
                 tp_done=bool(p.tp_done) if p else False, be_moved=bool(p.be_moved) if p else False, tp_price=None)
        if side not in ("long", "short") or not mkt:
            continue
        if p:
            tp = partial_tp_target(side, p.entry_price, _init_stop(p), k)
            r["init_stop"] = _init_stop(p)
        else:
            tp = partial_tp_target(side, float(r.get("ref_price") or 0), float(r.get("stop_price") or 0), k)
        r["tp_price"] = tp if tp == tp else None
        try:
            lot = lots.spec(cfg["venue"], r["symbol"], mkt)
            r.update(lots.describe(lot))
            if p:
                q = float(p.qty)
            else:
                px = float(r.get("ref_price") or 0)
                q = lots.floor_qty(float(r.get("target_notional_usdt") or 0) / px, lot, px) if px > 0 else 0.0
                if r.get("target_notional_usdt") and q <= 0:
                    r["qty_note"] = "低于最小下单量"
                r["target_qty"] = q
                r["target_notional_usdt"] = q * px
                r["target_weight"] = q * px / eq if eq else 0
                if r.get("stop_pct"):
                    r["risk_usdt"] = q * px * float(r["stop_pct"])
            r["target_contracts"] = lots.contracts(q, lot) if lot.is_contract else None
        except Exception as e:  # noqa: BLE001 —— 精度拿不到：数量按未取整显示并注明
            r["qty_note"] = f"下单精度不可用：{e}"[:120]


def _equity_near(ledger: list[dict], when: str, fallback: float) -> float:
    """Ledger equity at or just before entry; else the first snapshot / starting capital."""
    if not ledger:
        return fallback
    before = [float(r["equity_usdt"]) for r in ledger if r.get("time") and when and r["time"] <= when]
    if before:
        return before[-1]
    return float(ledger[0].get("equity_usdt") or fallback)


def _log_order(**kw):
    book().log_order(**kw)


def _trader(cfg):
    from . import vault
    keys = vault.get_keys(cfg["venue"])
    if not keys:
        return None
    if cfg["venue"] == "okx":
        from .live.okx import OkxTrader
        return OkxTrader(keys, demo=cfg["live"]["okx_demo"])
    from .live.gate import GateTrader
    return GateTrader(keys, testnet=cfg["live"]["gate_testnet"])


def block_active(bk, sym: str, row: dict, fast_exit_research: bool = False) -> bool:
    """止损锁是否仍然有效，与回测一致：止损之后只要有任一根已收盘 K 线的信号与被锁方向不同，就解锁。
    引擎可能错过中间的检查（停机/暂停），所以除了看最新信号，还看当前信号段之前那一段的
    最后一根 K 线是否在止损成交之后收盘。

    「快速离场」（5m 盘中离场）在模拟盘 / 实盘已停用（只在研究脚本显式打开），旧版代码按它平仓时写下的锁不再有效：
    否则信号仍是同向时会一直空仓、不再开回（kean 本地 11-14 01:40–02:15 北京时间 8 笔空单被快速离场后不再开仓），
    与从未启用快速离场的回测基线不一致。"""
    b = bk.blocks.get(sym)
    sig = int(row.get("signal") or 0)
    if not b or sig != b:
        return False
    if not fast_exit_research:
        try:
            if bk.last_close_reason(sym) == "快速离场":
                return False
        except Exception:  # noqa: BLE001 —— 查不到成交记录时按原规则
            pass
    prev_end, stop_t = row.get("prev_run_close") or "", bk.last_stop_time(sym)
    if prev_end and stop_t:
        try:
            if pd.Timestamp(prev_end) > pd.Timestamp(stop_t):
                return False
        except (ValueError, TypeError):
            pass
    return True


def clamp_spot_sell(tr, venue: str, sym: str, qty: float, price: float) -> tuple[float, str]:
    """现货平多（卖出）数量夹到交易所实际可用余额。

    OKX / Gate 现货市价买入的手续费默认从到手的币里扣（买 Q 实得约 Q × (1 − 0.10%)），账本按 Q 记，
    直接卖 Q 会因余额不足被拒、仓位留在交易所。卖出数量取 min(账本数量, 可用余额)，再按交易所步长向下取整。
    查不到余额时按原数量发（由交易所决定），不猜。返回 (数量, 说明)。"""
    fn = getattr(tr, "spot_available", None)
    if fn is None:
        return qty, ""
    try:
        avail = float(fn(sym[:-4] if sym.endswith("USDT") else sym))
    except Exception as e:  # noqa: BLE001
        return qty, f"可用余额查询失败，按账本数量发单：{e}"
    if avail + 1e-12 >= qty:
        return qty, ""
    from . import lots
    try:
        q = lots.floor_qty(avail, lots.spec(venue, sym, "spot"), price)
    except Exception:  # noqa: BLE001
        q = avail
    return q, f"可用余额 {avail:.12g} 小于账本数量 {qty:.12g}（买入手续费从币里扣），卖出 {q:.12g}"


def _halt_after_live_error(sym: str) -> str:
    """实盘发单失败时，纸面账本已经按成交记账（平仓已平 / 开仓已开），与交易所不再一致。
    自动暂停该币的信号自动开平（与界面「暂停」同一开关，持久化），避免在账本与交易所不一致时继续反手 / 重新开仓；
    ATR 止损仍按账本执行。核对交易所持仓后在界面恢复。返回写进订单日志的说明。"""
    try:
        bk = book()
        bk.halts.add(sym)
        bk.save()
        return "｜已自动暂停该币自动开平，请核对交易所持仓后恢复"
    except Exception as e:  # noqa: BLE001
        return f"｜自动暂停失败：{e}"[:60]


def _route(cfg, sym, market, action, qty, price):
    """纸面执行之外，若实盘闸门全部通过才会发单；否则只记录被拦截原因。"""
    mode = "live" if S.live_armed(cfg) else "paper"
    if mode == "paper":
        _log_order(mode="paper", venue=cfg["venue"], symbol=sym, market=market, action=action, qty=qty,
                   ref_price=price, status="paper_filled", detail="纸面成交")
        return "paper_filled"
    ok, reasons = guard.check(cfg, cfg["venue"])
    if not ok:
        _log_order(mode="live", venue=cfg["venue"], symbol=sym, market=market, action=action, qty=qty,
                   ref_price=price, status="blocked", detail="；".join(reasons))
        return "blocked"
    try:
        tr = _trader(cfg)
        spec = get_client(cfg["venue"]).perp_spec(sym) if market == "perp" else None
        if market == "spot" and action == "close_long":
            qty, note = clamp_spot_sell(tr, cfg["venue"], sym, qty, price)
            if qty <= 0:
                _log_order(mode="live", venue=cfg["venue"], symbol=sym, market=market, action=action, qty=0,
                           ref_price=price, status="error", detail=(note[:240] + _halt_after_live_error(sym)))
                return "error"
        else:
            note = ""
        lev = 1
        if market == "perp":
            p_ = _BOOK.positions.get(sym) if _BOOK is not None else None
            lev = int(p_.leverage) if p_ is not None and p_.market == "perp" else int(cfg["risk"].get("perp_leverage", 1) or 1)
            lev = max(1, min(100, lev))  # 实盘杠杆上限 100 倍
        res = tr.place_order(cfg, sym, market, action, qty, price, spec, leverage=lev)
        _log_order(mode="live", venue=cfg["venue"], symbol=sym, market=market, action=action, qty=qty,
                   ref_price=price, status="sent", detail=((note + "｜") if note else "") + str(res)[:300])
        return "sent"
    except Exception as e:  # noqa: BLE001
        _log_order(mode="live", venue=cfg["venue"], symbol=sym, market=market, action=action, qty=qty,
                   ref_price=price, status="error", detail=str(e)[:240] + _halt_after_live_error(sym))
        return "error"


def run_cycle(cfg: dict | None = None, note: str = "") -> dict:
    with CYCLE_LOCK:
        cfg = cfg or S.load()
        from . import adaptive as AD
        cfg = AD.effective_cfg(cfg)  # 自动调参覆盖（热加载：每个周期都重新读取）
        bk = book(cfg)
        warm_events = []
        if WS.enabled(cfg) and WS.pending(bk):  # 可选热启动（默认关闭）：全新账本按同代码连续回测的当前持仓 / 止损锁初始化，只做一次
            try:
                wsig = compute_signals(cfg, with_quotes=False)
                warm_events = WS.apply(cfg, bk, {r["symbol"]: r for r in wsig["rows"] if not r.get("error")}, _quote, lot_floor)
            except Exception as e:  # noqa: BLE001 —— 热启动失败不开仓，下个周期重试；不回退到冷启动
                log.warning("热启动失败：%s", e)
                return {"time": iso(utcnow()), "time_la": la(utcnow()), "time_sh": sh(utcnow()), "events": [],
                        "errors": {"warm_start": str(e)[:300]}, "snapshot": bk.snapshot("热启动失败，下个周期重试")}
        cfg = vol_scaled_cfg(cfg, bk)  # 可选组合波动率目标：入场与调仓的风险/权重上限 × k（默认关闭 k=1）
        venue, st, rk = cfg["venue"], cfg["strategy"], cfg["risk"]
        # 取消勾选但仍有持仓的币（deselect_policy=keep）：照常按信号 / 止损管理到离场，但不再新开（入场只看 cfg["symbols"]）
        extra = [s for s in bk.positions if s not in cfg["symbols"]]
        sig = compute_signals({**cfg, "symbols": list(cfg["symbols"]) + extra} if extra else cfg, with_quotes=False)
        events, errors = list(warm_events), dict(sig["errors"])
        rows = {r["symbol"]: r for r in sig["rows"] if not r.get("error")}
        sweep_gap_stops(cfg, bk, events)  # 停机缺口内已触及的止损先补平（与回测同一状态：离场 + 锁定）
        gap_audit(cfg, bk, events)  # 可选（默认关）：持仓期内更早、已结束的停机段补审止损
        # 1) 用最新公共价格给持仓计价
        prices = {}
        for s, p in list(bk.positions.items()):
            try:
                px, kind, q = _quote(venue, s, p.market)
                prices[s] = (px, kind, q)
                bk.mark(s, px, iso(q.ts), q.data_source)
            except MarketDataError as e:
                errors[s] = f"报价失败：{e}"
        events += apply_funding(cfg, bk)  # 资金费（永续多空都计）
        # 2) 离场：信号改变 / 触及止损
        for s, p in list(bk.positions.items()):
            if s not in prices:
                continue
            px, kind, q = prices[s]
            reason = None
            row = rows.get(s)
            if row and row.get("side") != p.side and s not in bk.halts:
                reason = "信号反转" if row.get("side") != "flat" else "信号转空仓"
            elif _exit_checks(cfg, bk, s, p, px, kind, q, events):
                continue
            elif s not in bk.halts and fast_exit_now(cfg, s, p):
                reason = "快速离场"
                bk.blocks[s] = p.direction
            if reason:
                pnl = bk.close(s, px, kind, reason, venue, data_source=q.data_source, price_time=iso(q.ts))
                _route(cfg, s, p.market, "close_long" if p.side == "long" else "close_short", p.qty, px)
                events.append(f"{s} 平{('多' if p.side == 'long' else '空')} {p.qty:.6g} @ {px:g}（{reason}，盈亏 {pnl:+.2f}）")
        for s in list(bk.positions):  # 杠杆设置变化 / 止损移动后：按当前均价与止损重算杠杆、保证金、强平价
            relever(cfg, bk, s)
        # 解除止损锁
        for s in list(bk.blocks):
            if s in rows and not block_active(bk, s, rows[s], bool(st.get("_fast_exit_research"))):
                bk.blocks.pop(s)
        bk.save()
        # 3) 入场（多个新仓按剩余总敞口额度等比缩放，并预留手续费）
        eq = bk.equity()
        want = {}
        for s in cfg["symbols"]:
            r = rows.get(s)
            if not r or s in bk.positions or s in bk.halts or r["signal"] == 0 or block_active(bk, s, r, bool(st.get("_fast_exit_research"))) or r.get("trend_ok") is False or r.get("regime_ok") is False or r.get("chop_ok") is False or r.get("elder_ok") is False or r.get("bias_ok") is False or r.get("lending_ok") is False or r.get("custody_ok") is False or r.get("cryptoeq_ok") is False or r.get("usd_ok") is False or r.get("cp_ok") is False or r.get("mof_ok") is False or r.get("backstop_ok") is False or r.get("levtok_ok") is False or r.get("btcgold_ok") is False or r.get("cfpb_ok") is False or r.get("voldom_ok") is False or r.get("volfb_ok") is False or r.get("gatevote_ok") is False or r.get("macrovote_ok") is False or r.get("state") == "short_paused":
                continue
            if r["side"] == "long" and not rk["allow_spot_long"] or r["side"] == "short" and not rk["allow_perp_short"]:
                continue
            try:
                px, kind, q = _quote(venue, s, r["market"])
            except MarketDataError as e:
                errors[s] = f"报价失败：{e}"
                continue
            # 止损所用 ATR 必须来自该市场自己的 K 线（做多=现货，做空=永续）
            if r["signal_market"] != r["market"]:
                errors[s] = f"{r['market']} K 线不可用，跳过入场"
                continue
            nvm = float(r.get("name_vol_mult", 1.0) or 1.0)  # 单币波动率封顶（compute_signals 已算）
            z = size(side=r["side"], equity=eq, price=px, atr=r["atr"], max_risk=rk["max_risk_per_trade"] * nvm,
                     max_weight=rk["max_weight_per_name"] * nvm, atr_mult=st["atr_stop_mult"])
            if z.notional > 0:
                want[s] = (r, px, kind, z, q)
        room = eq * rk["max_gross_exposure"] - bk.gross()
        alloc = scale_to_room({s: w[3].notional for s, w in want.items()}, room, bk.fee)
        levs = {s: LV.pick(r["side"], px, z.stop_price, float(rk.get("perp_leverage", 1) or 1), venue, s, fee=bk.fee_for("perp"),
                           notional=alloc[s]) for s, (r, px, kind, z, q) in want.items() if r["market"] == "perp"}
        if cfg.get("_exposure_mult", 1.0) != 1.0:  # 放大敞口时：新仓保证金合计不超过可用保证金
            need_m = sum(alloc[s] / (levs[s]["lev"] if s in levs else 1.0) for s in want)
            free_m = max(0.0, eq - bk.margin_used()) / (1 + bk.fee)
            if need_m > free_m and need_m > 0:
                alloc = {s: v * free_m / need_m for s, v in alloc.items()}
        for s, (r, px, kind, z, q) in want.items():
            if alloc[s] < 1.0:
                continue
            qty = lot_floor(cfg, s, r["market"], alloc[s] / px, px)  # 按官方精度向下取整（币数量 / 整张）
            if qty <= 0:
                errors[s] = f"建议 {alloc[s]:.2f} U 低于该市场最小下单量，未开仓"
                continue
            lv = levs.get(s) or {"lev": 1.0, "liq": 0.0, "reason": ""}
            bk.open(symbol=s, market=r["market"], side=r["side"], qty=qty, price=px, price_kind=kind,
                    stop=z.stop_price, signal_bar=r["as_of"], reason=f"{r['advice']}信号（{st['rule_id']}）", venue=venue,
                    data_source=q.data_source, price_time=iso(q.ts), leverage=lv["lev"], liq_price=lv["liq"], lev_reason=lv["reason"])
            _route(cfg, s, r["market"], "open_long" if r["side"] == "long" else "open_short", qty, px)
            mk = "现货" if r["market"] == "spot" else f"永续 {lv['lev']:g}x"
            events.append(f"{s} 开{('多' if r['side'] == 'long' else '空')}·{mk} {qty:.6g} @ {px:g}，止损 {z.stop_price:.6g}"
                          + (f"，强平 {lv['liq']:.6g}" if r["market"] == "perp" and lv["liq"] else "")
                          + (f"（{lv['reason']}）" if lv["reason"] else ""))
        opened = {s for s in want if s in bk.positions and alloc.get(s, 0) >= 1.0}
        # 4) 每根新收盘 K 线调仓一次（rebalance_band；公式与回测第 2c 步相同，见 qtw/rebalance.py）
        events += _rebalance(cfg, bk, {k: v for k, v in rows.items() if k in cfg["symbols"]}, opened, errors)
        # 5) 信号变化日志（旧 → 新 + 本周期对该标的的动作）
        try:
            acts = {}
            for e in events:
                sym_ = e.split(" ", 1)[0]
                acts[sym_] = (acts.get(sym_, "") + "；" if sym_ in acts else "") + e.split(" ", 1)[-1]
            signal_log.record([r for r in sig["rows"] if not r.get("error")], acts, venue, bk.conn)
        except Exception as e:  # noqa: BLE001 — 日志失败不影响交易
            log.warning("信号日志写入失败：%s", e)
        snap = bk.snapshot(note or ("; ".join(events)[:240] if events else "无变化"))
        export_paper_csv(cfg)
        return {"time": snap["time"], "time_la": la(utcnow()), "time_sh": sh(utcnow()), "events": events, "errors": errors, "snapshot": snap}



def rebalance_new_qty(cur: float, want: float, floor) -> float | None:
    """调仓目标数量按官方精度落地：差额向下取整（floor = 按步长 / 最小量 / 最小金额取整，低于最小返回 0）。
    差额取整为 0 → None（不动）；减仓后剩余持仓若低于最小下单量 / 最小金额也返回 None——
    否则会留下交易所无法再单独平掉的尘埃仓（分批止盈已有同样的保护）。"""
    dq = floor(abs(want - cur))
    if dq <= 0:
        return None
    new = cur + (dq if want > cur else -dq)
    if new <= 0:
        return None
    if new < cur and floor(new) <= 0:
        return None
    return new


def _rebalance(cfg, bk, rows: dict, opened: set, errors: dict) -> list[str]:
    """CYCLE_LOCK 已持有。新收盘 K 线后第一次周期：把已有持仓调向目标名义（见 qtw/rebalance.py）。"""
    from . import rebalance as RB
    st = cfg["strategy"]
    if float(st.get("rebalance_band", 0) or 0) <= 0 or not bk.positions:
        return []
    bars = [r["as_of"] for r in rows.values() if r.get("as_of")]
    if not bars:
        return []
    bar = max(bars)
    if RB.last_bar(bk.conn) == bar:
        return []  # 这根 K 线已评估过
    held, prices, kinds, atrs = {}, {}, {}, {}
    for s, p in bk.positions.items():
        r = rows.get(s)
        if s in opened or s in bk.halts or not r or r.get("side") != p.side or p.tp_done:  # 已分批止盈的不再调仓（与回测一致）
            continue
        try:
            px, kind, q = _quote(cfg["venue"], s, p.market)
        except MarketDataError as e:
            errors[s] = f"报价失败，跳过调仓：{e}"
            continue
        if not _px_ok(px):
            continue
        held[s], prices[s], kinds[s], atrs[s] = p, px, (kind, q), r.get("atr")
    new_n = sum(abs(bk.positions[s].qty * bk.positions[s].mark_price) for s in opened if s in bk.positions)
    plan = RB.plan(held, prices, atrs, equity=bk.equity(), new_notional=new_n, cfg=cfg, gross_now=bk.gross(), fee=bk.fee,
                   name_mult={s: float(rows[s].get("name_vol_mult", 1.0) or 1.0) for s in held})
    events = []
    for it in plan:
        s, px = it["symbol"], it["price"]
        p = bk.positions[s]
        kind, q = kinds[s]
        delta = float(it["delta_usdt"])
        if delta > 0 and cfg.get("_exposure_mult", 1.0) != 1.0:  # 放大敞口时：调仓加仓所需保证金不能超过可用保证金（与回测一致）
            free_m = bk.equity() - bk.margin_used()
            delta = min(delta, max(0.0, free_m) * max(1.0, float(p.leverage or 1.0)) / (1 + bk.fee))
            if delta < 1.0:
                continue
        new_qty = rebalance_new_qty(p.qty, max(0.0, p.qty + delta / px),
                                    lambda x, _s=s, _m=p.market, _px=px: lot_floor(cfg, _s, _m, x, _px))
        if new_qty is None:
            continue  # 差额低于最小下单量，或减仓后剩余低于最小下单量（尘埃仓）
        side, mkt = p.side, p.market
        res = bk.resize(s, new_qty, px, kind, f"调仓（目标 {it['target_usdt']:.2f} USDT，偏离>{float(st['rebalance_band']):.0%}）",
                        cfg["venue"], data_source=q.data_source, price_time=iso(q.ts))
        relever(cfg, bk, s)  # 加权均价变了：重算杠杆 / 强平价，保证止损仍先于强平
        if res["action"] == "reduce":
            _route(cfg, s, mkt, "close_long" if side == "long" else "close_short", res["qty"], px)
            events.append(f"{s} 减仓{('多' if side == 'long' else '空')} {res['qty']:.6g} @ {px:g}（调仓，已实现 {res['pnl']:+.2f}）")
        elif res["action"] == "add":
            _route(cfg, s, mkt, "open_long" if side == "long" else "open_short", res["qty"], px)
            events.append(f"{s} 加仓{('多' if side == 'long' else '空')} {res['qty']:.6g} @ {px:g}（调仓，止损不变 {p.stop_price:.6g}）")
    RB.set_last_bar(bk.conn, bar)
    return events


_FAST_CACHE: dict = {}


def fast_frame(cfg: dict, sym: str, market: str, tf: str, n: int):
    """快速层 K 线：5m / 1d 用官方原生 K 线；10m 由官方 1m 聚合（qtw/fastlayer.aggregate）。都走 SQLite 缓存。"""
    from . import fastlayer
    if tf == "10m":
        raw = mcache.candles(cfg["venue"], sym, "1m", min(3000, 10 * n + 20), market)
        return fastlayer.aggregate(raw, 10, 1)
    return mcache.candles(cfg["venue"], sym, tf, n, market)


def fast_exit_now(cfg: dict, sym: str, p) -> bool:
    """快速离场（strategy.fast_exit_tf ≠ off）：最新已收盘快周期 K 线（收盘晚于入场时间）已逆持仓方向破 EMA(n) 连续 confirm 根。
    与回测 FastSeries.walk 的 fast 事件同一判定（fastlayer.ema_break_flags）。数据拿不到时不触发。"""
    from . import fastlayer
    st = cfg.get("strategy") or {}
    tf = str(st.get("fast_exit_tf", "off") or "off")
    if tf == "off" or not st.get("_fast_exit_research"):
        # 2026-11-14：模拟盘 / 实盘不再做快速离场（研究全面劣于不离场，回测基线也从未启用）。只有研究脚本显式置
        # strategy._fast_exit_research=True 才会走下面的判定；盘中离场只剩真实触及的 ATR / 保本止损与（可选）止盈。
        return False
    n, k = int(st.get("fast_exit_n", 50) or 50), int(st.get("fast_exit_confirm", 2) or 1)
    try:
        df = fast_frame(cfg, sym, p.market, tf, max(4 * n, 200))
        if len(df) < n + k:
            return False
        if pd.Timestamp(df["close_time"].iloc[-1]) <= pd.Timestamp(p.entry_time):
            return False
        bl, bs = fastlayer.ema_break_flags(df["close"].to_numpy(), n, k)
        return bool((bl if p.side == "long" else bs)[-1])
    except Exception as e:  # noqa: BLE001
        log.warning("快速离场判断失败 %s：%s", sym, e)
        return False


def _px_ok(x) -> bool:
    try:
        v = float(x)
        return math.isfinite(v) and v > 0
    except (TypeError, ValueError):
        return False


def _official_fill_px(cfg, p):
    """官方公共价（优先新报价，否则该持仓最后一次真实标记价）。永不编造价格。"""
    try:
        px, kind, q = _quote(cfg["venue"], p.symbol, p.market)
        if not _px_ok(px):
            raise MarketDataError("报价无效")
        return px, kind, q.data_source, iso(q.ts)
    except MarketDataError:
        if _px_ok(getattr(p, "mark_price", None)) and p.mark_time:
            return p.mark_price, f"last_real_mark@{p.mark_time}", p.mark_source or "", p.mark_time
        raise


def _close_one(cfg, bk, symbol: str, reason: str) -> dict:
    """CYCLE_LOCK 已持有。按市价（taker、分市场）平掉一只纸面持仓；实盘仅在闸门全开时由 _route 发单。"""
    p = bk.positions.get(symbol)
    if not p:
        return {"ok": False, "error": f"当前无 {symbol} 持仓", "symbol": symbol}
    try:
        px, kind, src, pt = _official_fill_px(cfg, p)
    except MarketDataError as e:
        return {"ok": False, "error": f"无官方报价，未平仓：{e}", "symbol": symbol}
    if not _px_ok(px):
        return {"ok": False, "error": "无官方报价，未平仓（不会编造价格）", "symbol": symbol}
    side, mkt, qty = p.side, p.market, p.qty
    fee_rate = bk.fee_for(mkt)
    # 手动平仓 / 一键清仓后像止损一样锁定同向再入场，直到信号方向改变：否则自动交易的下一轮（开始交易、机器恢复唤醒、
    # 下一根 4h 收盘）会按同一个旧信号立刻按市价重新开回去（kean 本地 11-13 23:32 同一分钟「买平 + 卖开」8 个币）。
    bk.blocks[symbol] = p.direction
    pnl = bk.close(symbol, px, kind, reason, cfg["venue"], data_source=src, price_time=pt)
    route_status = _route(cfg, symbol, mkt, "close_long" if side == "long" else "close_short", qty, px)
    return {
        "ok": True, "symbol": symbol, "market": mkt, "side": side, "qty": qty,
        "price": px, "price_kind": kind, "pnl": pnl, "fee_rate": fee_rate,
        "fee_bps": fee_rate * 10_000, "reason": reason,
        "live_armed": S.live_armed(cfg), "route_status": route_status,
        "events": [f"{symbol} 已平仓 @ {px:g}（{kind}），盈亏 {pnl:+.2f}"],
    }


def close_position(symbol: str, cfg: dict | None = None, reason: str = "手动平仓") -> dict:
    """按最新官方价手动平掉一只持仓。市价腿按该市场 taker 费率记账。实盘默认关闭。"""
    cfg = cfg or S.load()
    symbol = str(symbol or "").strip().upper()
    with CYCLE_LOCK:
        bk = book(cfg)
        out = _close_one(cfg, bk, symbol, reason)
        if out.get("ok"):
            bk.snapshot(f"{reason} {symbol}")
            export_paper_csv(cfg)
        return out


def flatten_all(cfg: dict | None = None, reason: str = "一键清仓") -> dict:
    """按最新官方价平掉全部纸面持仓。不关闭自动交易、不改变实盘开关（与紧急停止不同）。"""
    cfg = cfg or S.load()
    with CYCLE_LOCK:
        bk = book(cfg)
        events, errors, closed = [], {}, []
        for s in list(bk.positions):
            out = _close_one(cfg, bk, s, reason)
            if out.get("ok"):
                events.extend(out["events"])
                closed.append(out)
            else:
                errors[s] = out.get("error") or "平仓失败"
        if closed:
            bk.snapshot(f"{reason}：平掉 {len(closed)} 个持仓")
            export_paper_csv(cfg)
        return {
            "ok": not errors, "events": events, "errors": errors, "closed": closed,
            "live_armed": S.live_armed(cfg), "remaining": list(bk.positions),
        }


def set_halt(symbol: str, halted: bool, cfg: dict | None = None) -> dict:
    """停止/恢复该标的的信号自动开平。ATR 止损仍然生效。停止在平仓后仍阻止重新开仓，直到恢复。"""
    cfg = cfg or S.load()
    symbol = str(symbol or "").strip().upper()
    if not symbol:
        return {"ok": False, "error": "缺少标的", "halted": False}
    with CYCLE_LOCK:
        bk = book(cfg)
        if halted:
            bk.halts.add(symbol)
        else:
            bk.halts.discard(symbol)
        bk.save()
        return {"ok": True, "symbol": symbol, "halted": symbol in bk.halts}

def kill_switch(cfg: dict | None = None) -> dict:
    """紧急停止：关闭自动交易与实盘开关，并按最新公共价平掉全部纸面持仓。
    不向交易所发任何订单。若停止前实盘闸门是开着的，交易所上的实盘持仓不会被平：逐个写一条 not_sent 订单日志，
    并在返回的 events 里明确提示到交易所手动处理（否则账本显示已平、交易所仍持仓，容易误以为已经全部离场）。"""
    try:
        was_live = S.live_armed(cfg or S.load())
    except Exception:  # noqa: BLE001
        was_live = False
    cfg = S.update({"worker": {"enabled": False}, "live": {"mode": "paper", "live_enabled": False, "confirm_phrase": ""}})
    from . import worker
    worker.stop()
    with CYCLE_LOCK:
        bk = book(cfg)
        events = []
        for s, p in list(bk.positions.items()):
            try:
                px, kind, q = _quote(cfg["venue"], s, p.market)
                src, pt = q.data_source, iso(q.ts)
            except MarketDataError:
                # 拿不到新报价时使用该持仓最后一次真实公共标记价（明确标注时间），不编造价格
                px, kind, src, pt = p.mark_price, f"last_real_mark@{p.mark_time}", p.mark_source, p.mark_time
            qty, side, mkt = p.qty, p.side, p.market
            bk.blocks[s] = p.direction  # 重新「开始交易」后不按旧信号立刻开回去，等信号改变（与手动平仓同一规则）
            pnl = bk.close(s, px, kind, "紧急停止(Kill Switch)", cfg["venue"], data_source=src, price_time=pt)
            events.append(f"{s} 已平仓 @ {px:g}（{kind}），盈亏 {pnl:+.2f}")
            if was_live:
                _log_order(mode="live", venue=cfg["venue"], symbol=s, market=mkt,
                           action="close_long" if side == "long" else "close_short", qty=qty, ref_price=px,
                           status="not_sent", detail="紧急停止只平纸面账本，未向交易所发单；请到交易所手动处理该实盘持仓")
        if was_live and events:
            events.append("注意：停止前实盘已开启，紧急停止不会向交易所发单，交易所上的实盘持仓仍在，请到交易所手动平仓")
        bk.snapshot("Kill Switch：全部平仓并停止自动交易")
        export_paper_csv(cfg)
    return {"time": iso(utcnow()), "events": events}


def export_paper_csv(cfg: dict) -> list[str]:
    """把纸面账本导出为 output/ 下的 CSV 交付物。"""
    bk = book(cfg)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    pos_rows = []
    for p in bk.positions.values():
        pos_rows.append({"symbol": p.symbol, "market": p.market, "side": p.side, "qty": p.qty,
                         "entry_price": p.entry_price, "entry_time": p.entry_time, "mark_price": p.mark_price,
                         "mark_time": p.mark_time, "mark_source": p.mark_source, "venue": p.venue, "stop_price": p.stop_price,
                         "notional_usdt": p.qty * p.mark_price,
                         "weight": p.qty * p.mark_price / bk.equity() if bk.equity() else 0,
                         "unrealized_pnl_usdt": p.upnl()})
    for name, rows in (("paper_positions.csv", pos_rows), ("paper_fills.csv", bk.fills()),
                       ("paper_trades.csv", bk.trade_records()), ("paper_ledger.csv", bk.ledger()),
                       ("paper_orders.csv", bk.orders(100000)[::-1])):
        path = OUTPUT_DIR / name
        cols = list(rows[0].keys()) if rows else ["empty"]
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        out.append(str(path))
    return out


def export_signals_csv(sig: dict) -> str:
    path = OUTPUT_DIR / "signals.csv"
    rows = [r for r in sig["rows"] if not r.get("error")]
    cols = ["symbol", "venue", "market", "data_source", "source_host", "fetched_at", "rule_id", "signal", "spot_signal",
            "perp_signal", "conflict", "advice", "signal_market", "ref_price", "ref_price_kind", "ref_price_time",
            "ref_price_source", "spot_close", "perp_close", "bar_close", "sma_fast",
            "sma_slow", "atr", "as_of", "signal_since", "next_check", "target_notional_usdt", "target_qty",
            "target_weight", "stop_price", "risk_usdt", "capped_by", "state", "entry_timing", "exit_timing"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return str(path)
