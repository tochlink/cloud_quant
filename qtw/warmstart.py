"""可选：新纸面账本「热启动」（warm start，默认关闭）。

研究 docs/paper_start_policy.md / output/research_paper_start_policy_4h.csv（2026-11-29，强观察）：
新开的观察账本冷启动时按当时价格、新的 2×ATR 止损开所有在势信号的仓，并且没有止损锁记忆
（例如回测早已 ATR 止损、被锁定不再开空的 ETH 也会被开空）；连续回测持有的是更早开、止损更远的仓。
热启动 = 在账本第一次运行周期时，用同一套代码（qtw.backtest.run_backtest、同交易所官方 K 线与资金费、
同参数）跑连续回测，把它在最后一根已收盘 K 线上的状态搬进空账本：
  * 每个回测持仓：数量 qty_paper = qty_bt × (账本权益 / 回测权益)，按当前公共报价开（记一次吃单费），
    止损 = 回测当前止损（含保本 / 移动后的），初始止损 = 回测初始止损，tp_done / be_moved 照搬；
    当前报价已越过回测止损的不开（回测下一根就会止损）。
  * 回测仍有效的止损锁（锁定方向 == 最新信号）写入 paper_blocks（block_active 照常按信号变化解锁）。
  * 组合波动率目标（port_vol_target，默认 0.3）的权益历史：回测最后 SEED_BARS 根收盘权益按同一比例缩放后存进
    paper_state.warm_start_equity_json，engine.vol_scaled_cfg 把它接在账本自己的逐根收盘权益前面
    （否则新账本前 port_vol_lookback 根 k = 1，仓位比回测大 1/k，第一次调仓就会加仓）。
只在 strategy.paper_warm_start = True（环境变量 QTW_PAPER_WARM_START=1）且账本从未有过成交 / 持仓时执行一次，
paper_state 记下 warm_start_at，之后与普通账本完全相同。默认关闭，现有账本不受影响。
"""
from __future__ import annotations

import json
import logging
import math

import pandas as pd

from . import db
from .timeutil import iso, utcnow

log = logging.getLogger(__name__)
STATE_KEY = "warm_start_at"
SEED_KEY = "warm_start_equity_json"
SEED_BARS = 600
DEFAULT_BARS = 3000


def enabled(cfg: dict) -> bool:
    return bool((cfg.get("strategy") or {}).get("paper_warm_start", False))


def pending(bk) -> bool:
    """账本是全新的（无持仓、无任何成交）且还没做过热启动。"""
    if bk.positions:
        return False
    st = {r["key"]: r["value"] for r in bk._q("SELECT key, value FROM paper_state")}
    if st.get(STATE_KEY):
        return False
    return not bk._q("SELECT 1 FROM paper_fills LIMIT 1")


def backtest_state(cfg: dict, bars: int = DEFAULT_BARS) -> dict:
    """同代码连续回测在最后一根已收盘 K 线上的状态：{"as_of", "equity", "open": [Trade dict], "blocked": {sym: ±1}, "summary"}。"""
    from . import leverage as LV
    from .backtest import btc_spot_for_regime, run_backtest
    from .market import cache as mcache
    frames, errs = mcache.many(cfg["venue"], cfg["symbols"], cfg["strategy"]["interval"], bars)
    if not frames["spot"] or not frames["perp"]:
        raise RuntimeError(f"官方公共行情获取失败：{errs}")
    fund = None
    try:
        t0 = min(int(pd.Timestamp(d["open_time"].iloc[0]).value // 1_000_000) for d in frames["perp"].values())
        fund, _ = LV.funding_series(cfg["venue"], list(frames["perp"]), t0, fetch=True)
    except Exception as e:  # noqa: BLE001 —— 拿不到资金费就不计（与 /api/backtest 同口径）
        log.warning("热启动：资金费不可用：%s", e)
    btc_df, _ = btc_spot_for_regime(cfg, frames, bars)
    res = run_backtest(frames, cfg, funding=fund, btc_spot=btc_df)
    tr = res["trades"]
    opened = tr[tr["status"] == "open"].to_dict("records") if len(tr) else []
    eq = res["equity"]
    return {"as_of": res["summary"]["end_time"], "equity": float(eq["equity"].iloc[-1]), "open": opened,
            "equity_curve": [float(x) for x in eq["equity"].iloc[-SEED_BARS:]],
            "blocked": dict(res.get("final_blocked") or {}), "summary": res["summary"], "data_errors": errs}


def plan(state: dict, book_equity: float, quotes: dict, signals: dict | None = None) -> dict:
    """纯函数：回测状态 → 要开的仓与要写的锁。quotes = {sym: 当前价}；signals = {sym: 最新信号 ±1/0}（None = 不过滤锁）。"""
    scale = float(book_equity) / float(state["equity"]) if state.get("equity") else 0.0
    out, skipped = [], []
    for t in state["open"]:
        s, side = t["symbol"], t["side"]
        px = quotes.get(s)
        d = 1 if side == "long" else -1
        stop = float(t["stop_price"])
        init = float(t.get("init_stop") or float("nan"))
        if not (px and px > 0 and math.isfinite(px)):
            skipped.append((s, "无报价"))
            continue
        if d * (px - stop) <= 0:
            skipped.append((s, f"当前价 {px:g} 已越过回测止损 {stop:g}"))
            continue
        out.append({"symbol": s, "market": t["market"], "side": side, "qty": float(t["qty"]) * scale, "price": px,
                    "stop": stop, "init_stop": init if math.isfinite(init) and init > 0 else stop,
                    "tp_done": int(bool(t.get("tp_done"))), "be_moved": int(bool(t.get("be_moved"))),
                    "bt_entry_time": str(t["entry_time"]), "bt_entry_price": float(t["entry_price"]),
                    "bt_qty": float(t["qty"]), "bt_mark": float(t.get("exit_price") or float("nan"))})
    blocks = {s: int(v) for s, v in (state.get("blocked") or {}).items()
              if v and (signals is None or int(signals.get(s, 0) or 0) == int(v))}
    seed = [round(float(x) * scale, 6) for x in (state.get("equity_curve") or [])[-SEED_BARS:]]
    return {"scale": scale, "positions": out, "skipped": skipped, "blocks": blocks, "equity_seed": seed}


def seed_equity(bk) -> list[float]:
    """热启动时存下的（已缩放）回测逐根收盘权益；没做过热启动返回 []（普通账本不受影响）。"""
    try:
        r = bk._q("SELECT value FROM paper_state WHERE key=?", (SEED_KEY,))
        return [float(x) for x in json.loads(r[0]["value"])] if r else []
    except Exception:  # noqa: BLE001
        return []


def apply(cfg: dict, bk, rows: dict, quote, lot_floor, bars: int = DEFAULT_BARS) -> list[str]:
    """CYCLE_LOCK 已持有。执行一次热启动，返回事件文本。quote(venue, sym, market) -> (px, kind, q)。"""
    from . import leverage as LV
    venue = cfg["venue"]
    state = backtest_state(cfg, bars)
    quotes, qobj = {}, {}
    for t in state["open"]:
        try:
            px, kind, q = quote(venue, t["symbol"], t["market"])
            quotes[t["symbol"]], qobj[t["symbol"]] = float(px), (kind, q)
        except Exception as e:  # noqa: BLE001
            log.warning("热启动报价失败 %s：%s", t["symbol"], e)
    sigs = {s: int(r.get("signal") or 0) for s, r in rows.items()}
    p = plan(state, bk.equity(), quotes, sigs)  # 先按开仓前权益算比例（开仓手续费之后的权益差别很小）
    events = []
    for o in p["positions"]:
        s = o["symbol"]
        qty = lot_floor(cfg, s, o["market"], o["qty"], o["price"])
        if qty <= 0:
            events.append(f"{s} 热启动跳过（数量低于最小下单量）")
            continue
        kind, q = qobj[s]
        lv = {"lev": 1.0, "liq": 0.0, "reason": ""}
        if o["market"] == "perp":
            lv = LV.pick(o["side"], o["price"], o["stop"], float(cfg["risk"].get("perp_leverage", 1) or 1), venue, s,
                         fee=bk.fee_for("perp"), notional=qty * o["price"])
        bk.open(symbol=s, market=o["market"], side=o["side"], qty=qty, price=o["price"], price_kind=kind, stop=o["stop"],
                signal_bar=state["as_of"], reason=f"热启动（回测持仓 {o['bt_entry_time'][:16]} 入场 @ {o['bt_entry_price']:g}）",
                venue=venue, data_source=q.data_source, price_time=iso(q.ts), leverage=lv["lev"], liq_price=lv["liq"],
                lev_reason=lv["reason"])
        pos = bk.positions[s]
        pos.init_stop, pos.tp_done, pos.be_moved = o["init_stop"], o["tp_done"], o["be_moved"]
        events.append(f"{s} 热启动开{('多' if o['side'] == 'long' else '空')} {qty:.6g} @ {o['price']:g}，止损 {o['stop']:.6g}"
                      f"（回测 {o['bt_entry_time'][:16]} 入场）")
    for s, why in p["skipped"]:
        events.append(f"{s} 热启动未开：{why}")
    for s, v in p["blocks"].items():
        bk.blocks[s] = v
        events.append(f"{s} 热启动止损锁（{'多' if v > 0 else '空'}，信号改变前不开同向仓）")
    bk.save()
    with db.tx(bk.conn) as c:
        c.execute("INSERT OR REPLACE INTO paper_state(key,value) VALUES(?,?)", (STATE_KEY, iso(utcnow())))
        c.execute("INSERT OR REPLACE INTO paper_state(key,value) VALUES(?,?)", (SEED_KEY, json.dumps(p["equity_seed"])))
        c.execute("INSERT OR REPLACE INTO paper_state(key,value) VALUES(?,?)",
                  ("warm_start_info", f"as_of={state['as_of']};bt_equity={state['equity']:.4f};scale={p['scale']:.6f};"
                                      f"n_pos={len(p['positions'])};blocks={','.join(f'{k}:{v}' for k, v in p['blocks'].items())}"))
    return events
