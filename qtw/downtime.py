"""停机 / 重启后的事件型影子子账本口径（#13 / #14 / #25 共用，#26 只读视图随之继承）。

与回测一致的三条规则：
1. 到期补平：持有期（H 根）在停机期间已到，重启后按第一笔可用官方实时价立即平仓，并记录「计划到期 vs 实际离场」与晚了几根；
2. 不晚补开：触发 / 成交那根收盘距现在超过 GRACE_BARS 根，回测里的那笔入场已经不存在 → 不按更差的价格晚入场，记为 missed_downtime；
3. 停机缺口补扫：用官方公开 K 线（OKX / Gate）把缺口里的触发找出来，只记为 missed_downtime，绝不补记成交（不伪造回填成交）。
"""
from __future__ import annotations

GRACE_BARS = 1      # 触发 K 线收盘后最多晚这么多根仍可入场（1h 账本 = 1 小时）
MISSED_KEEP = 200   # 账本里最多保留的 missed_downtime 记录条数


def late_bars(event_close_ms: int, now_ms: int, bar_ms: int) -> float:
    """事件（触发 K 线收盘 / 计划到期）距现在晚了多少根（可为负 = 还没到）。"""
    return (int(now_ms) - int(event_close_ms)) / float(bar_ms)


def entry_stale(trigger_open_ms: int, now_ms: int, bar_ms: int, grace: int = GRACE_BARS) -> bool:
    """触发 K 线（开盘 trigger_open_ms）收盘后已经超过 grace 根 → 晚入场不等于回测入场。"""
    return late_bars(int(trigger_open_ms) + int(bar_ms), now_ms, bar_ms) > grace


def overdue_info(due_ms: int, now_ms: int, bar_ms: int) -> dict | None:
    """持仓已过计划到期：返回 {"scheduled_exit_ms", "overdue_bars"}；未到期返回 None。"""
    if int(now_ms) < int(due_ms):
        return None
    return {"scheduled_exit_ms": int(due_ms), "overdue_bars": int(late_bars(due_ms, now_ms, bar_ms))}


def record_missed(b: dict, rec: dict) -> bool:
    """把一条 missed_downtime 记录写进账本 b["missed"]（按 symbol + trigger 去重），新记录返回 True。"""
    lst = b.setdefault("missed", [])
    key = (rec.get("symbol"), rec.get("trigger"))
    if any((m.get("symbol"), m.get("trigger")) == key for m in lst):
        return False
    lst.append({"kind": "missed_downtime", **rec})
    if len(lst) > MISSED_KEEP:
        del lst[:-MISSED_KEEP]
    return True


def event_onsets(v, hold: int) -> list[int]:
    """事件型信号序列 v（-1/0/1）里每段持有的起点下标（触发 K 线）；首尾相接的连续段按 hold 切开。"""
    out, run = [], 0
    for i, x in enumerate(v):
        x = int(x)
        if x == 0:
            run = 0
            continue
        if i == 0 or int(v[i - 1]) != x:
            run = 0
        if run == 0 or (hold > 0 and run % hold == 0):
            out.append(i)
        run += 1
    return out
