"""P&L 自适应仓位乘子（影子子账本 #22 / #23，可选，默认不影响任何既有策略）。

只作用于带 spec["pnl_adapt"] 的事件型短线影子子账本；#1 默认账本、#13 / #14 本体、实盘全部不经过这里。

状态：该子账本已平仓事件的「未缩放」篮子收益 r_j（= 篮内各币 pnl 之和 ÷ 各币名义之和，两者都随乘子线性缩放，比值即乘子为 1 时的等价收益；
用未缩放口径，乘子很小时也不会冻结状态）。
乘子（入场前一次算出，整篮同乘，作用于单币名义上限与单笔风险）：
    E_N = mean(r_{j-N..j-1})，mu = mean(r_0..r_{j-1})（扩展均值），样本不足 N+3 笔 → 乘子 1
    mult = clip(1 + sgn × k × (E_N − mu) / s, lo, hi)      sgn = +1 顺势（预先登记的首选）/ −1 逆势 / 0 关闭
参数热加载：每次决策都重读 DATA_DIR/pnl_adapt.conf（key=value，一行一个，# 注释），无需重启；缺省用 spec["pnl_adapt"]。
键：enabled(0/1) N k s lo hi sgn。文件不存在或坏行 → 忽略该行，用默认。
"""
from __future__ import annotations

import logging
import math
import threading

from . import paths

log = logging.getLogger(__name__)
CONF_NAME = "pnl_adapt.conf"
DEFAULTS = {"enabled": 1, "N": 3, "k": 0.5, "s": 0.02, "lo": 0.25, "hi": 1.5, "sgn": 1}
_LOCK = threading.Lock()
_CACHE: dict = {"mtime": None, "vals": {}}


def conf_path():
    return paths.DATA_DIR / CONF_NAME


def read_conf() -> dict:
    """热加载：按文件 mtime 缓存；每行 key=value，坏行跳过。"""
    p = conf_path()
    try:
        mt = p.stat().st_mtime_ns
    except OSError:
        with _LOCK:
            _CACHE.update(mtime=None, vals={})
        return {}
    with _LOCK:
        if _CACHE["mtime"] == mt:
            return dict(_CACHE["vals"])
    vals: dict = {}
    try:
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if "=" not in line:
                continue
            k, v = (x.strip() for x in line.split("=", 1))
            if k in DEFAULTS:
                try:
                    f = float(v)
                    if math.isfinite(f):
                        vals[k] = f
                except ValueError:
                    log.warning("pnl_adapt.conf 忽略坏行: %s", line)
    except OSError:
        return {}
    with _LOCK:
        _CACHE.update(mtime=mt, vals=vals)
    return dict(vals)


def params(spec_params: dict | None) -> dict:
    p = dict(DEFAULTS)
    p.update(spec_params or {})
    p.update(read_conf())
    p["N"] = max(1, int(p["N"]))
    p["sgn"] = 0 if float(p["sgn"]) == 0 else (1 if float(p["sgn"]) > 0 else -1)
    lo, hi = float(p["lo"]), float(p["hi"])
    p["lo"], p["hi"] = (min(lo, hi), max(lo, hi))
    p["s"] = float(p["s"]) if float(p["s"]) > 0 else DEFAULTS["s"]
    return p


def multiplier(hist: list[float], p: dict) -> tuple[float, dict]:
    """hist = 已平仓事件的未缩放篮子收益（按时间顺序）。返回 (乘子, 诊断)。"""
    n = len(hist)
    N = int(p["N"])
    info = {"n_hist": n, "N": N, "k": float(p["k"]), "sgn": int(p["sgn"]), "enabled": int(p["enabled"])}
    if not int(p["enabled"]) or int(p["sgn"]) == 0 or n < N + 3:
        return 1.0, {**info, "mult": 1.0, "why": "off" if not int(p["enabled"]) or int(p["sgn"]) == 0 else "warmup"}
    e = sum(hist[n - N:]) / N
    mu = sum(hist) / n
    m = 1.0 + int(p["sgn"]) * float(p["k"]) * (e - mu) / float(p["s"])
    m = min(max(m, float(p["lo"])), float(p["hi"]))
    return float(m), {**info, "mult": float(m), "E_N": e, "mu": mu, "why": "adapt"}


def record_close(b: dict, trade: dict) -> None:
    """一笔仓位平掉时累计该事件（signal_bar）的 pnl 与名义；该事件所有仓位平完后追加一条篮子收益 Σpnl / Σ名义 到 b["adapt_hist"]。
    pnl 与名义都随乘子线性缩放，比值就是乘子为 1 时的等价（未缩放）收益。"""
    sb = str(trade.get("signal_bar") or trade.get("entry_time"))
    g = b.setdefault("adapt_groups", {}).setdefault(sb, {"pnl": 0.0, "notional": 0.0})
    g["pnl"] += float(trade["pnl_usdt"])
    g["notional"] += float(trade["notional"])
    if any(str(p.get("signal_bar") or p.get("entry_time")) == sb for p in b["positions"].values()):
        return
    done = b["adapt_groups"].pop(sb)
    r = done["pnl"] / done["notional"] if done["notional"] > 0 else 0.0
    b.setdefault("adapt_hist", []).append(float(r))
