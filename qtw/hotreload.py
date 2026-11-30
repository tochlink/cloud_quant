"""热加载（不重启生效）：策略参数 + 策略代码。

* 参数：后台线程每 POLL_SEC 秒比对「已保存设置（风控 → 策略参数，SQLite）+ 自动调参覆盖（adaptive_params）」的策略 / 风控 / 费率，
  有变化就记一张「参数 / 旧值 / 新值」表到日志与 SQLite（param_changes 表），并立即唤醒 worker 用新参数跑一轮决策
  （信号、开平、反手；调仓每根 K 线只做一次）。
* 代码：RELOADABLE 里的模块文件（qtw/strategy.py、qtw/adaptive.py、qtw/rebalance.py、qtw/settings.py 默认值文件；
  2026-11-30 起还有交易引擎 qtw/engine.py、各入场闸门 qtw/*_gate.py 等、热启动 qtw/warmstart.py，以及本文件自身）
  修改时间变化 → 先编译检查，再 importlib.reload；成功后把其它 qtw 模块里 `from .x import f` 绑定的旧函数换成新函数。
  编译失败 / 执行出错 / 必需函数缺失 / 运行状态没保住 → 原样恢复旧模块（继续用上一版），并记录错误。
  engine 的运行状态（_BOOK 账本对象、_BOOK_LOCK、CYCLE_LOCK、_MARK、_ALIVE）在模块里用 globals().get 沿用，重载不新建账本、
  不换锁；纯缓存清空后按新代码重算。环境变量 QTW_HOT_RELOAD_ENGINE=0 → 只热加载原来四个模块（engine / 闸门改动仍需重启）。
  仍需重启才生效的：app.py（路由）、paper.py / db.py（账本存储）、stream.py / market（行情连接）、*_shadow.py（影子账线程）。
* 持仓：热加载只换参数与函数，不碰纸面账本 / 持仓 / 止损；已有持仓保留原止损，离场按新参数的信号与止损判定，不会成为孤儿仓。
  重载与交易周期互斥（持有 engine.CYCLE_LOCK 时才换模块）。
"""
from __future__ import annotations

import importlib
import json
import logging
import os
import sys
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)
POLL_SEC = 5.0
_GATES = ("lending", "custody", "cryptoeq", "usd_gate", "cp_gate", "mof_gate", "backstop_gate", "levtok_gate",
          "btcgold_gate", "cfpb_gate", "voldom_gate", "volfb_gate")
RELOADABLE = {
    "qtw.settings": ("load", "save", "update", "validate", "DEFAULTS"),
    "qtw.strategy": ("indicators", "combine", "side_of", "trend_ok", "btc_regime_blocks_long", "name_vol_mult"),
    "qtw.adaptive": ("trend_size_mult", "combine_mult", "bias_blocks_short", "effective_cfg", "retune_once"),
    "qtw.rebalance": ("plan",),
}
# 交易引擎及其依赖（2026-11-30 kean t94u：代码改动不重启就生效）。顺序 = 重载顺序：依赖先于 engine，本文件最后。
ENGINE_RELOADABLE = {
    **{f"qtw.{g}": ("gate_cfg", "block_mask", "state") for g in _GATES},
    "qtw.warmstart": ("enabled", "pending", "apply"),
    "qtw.engine": ("book", "run_cycle", "compute_signals", "poll_stops", "sweep_gap_stops", "_exit_checks",
                   "close_position", "flatten_all", "kill_switch", "CYCLE_LOCK", "_BOOK_LOCK"),
    "qtw.hotreload": ("check_once", "reload_module", "status", "start", "stop"),
}
if os.environ.get("QTW_HOT_RELOAD_ENGINE", "1").strip().lower() not in ("0", "false", "off", "no"):
    RELOADABLE.update(ENGINE_RELOADABLE)
# 进程内共享、重载后必须仍是同一个对象的名字（模块里已用 globals().get 沿用；这里再校验 + 兜底恢复）
PRESERVE = {
    "qtw.settings": ("_LOCK",),
    "qtw.engine": ("_BOOK", "_BOOK_LOCK", "CYCLE_LOCK", "_MARK", "_ALIVE"),
    **{f"qtw.{g}": ("_LOCK",) for g in _GATES},
}
WATCH_SECTIONS = ("strategy", "risk", "fees", "symbols", "venue")

# 本模块也可热加载：运行状态沿用旧对象（后台线程、停止事件、快照、锁都不重建）
_state = globals().get("_state") or {"running": False, "last_check": "", "last_change": None, "last_reload": None,
                                     "last_error": "", "changes": 0, "reloads": 0}
_stop = globals().get("_stop") or threading.Event()
_thread: threading.Thread | None = globals().get("_thread")
_snap: dict = globals().get("_snap") or {"params": None, "mtimes": {}}
_lock = globals().get("_lock") or threading.Lock()
_boot_mtimes: dict = globals().get("_boot_mtimes") or {}   # 进程内首次看到的 qtw 模块文件修改时间
_stale_warned: set = globals().get("_stale_warned") or set()
_reload_failed: dict = globals().get("_reload_failed") or {}   # 模块 → 最近一次重载失败原因（成功后清除）


def _flatten(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(_flatten(v, f"{prefix}{k}."))
    else:
        out[prefix[:-1]] = d
    return out


def params_snapshot(cfg: dict | None = None) -> dict:
    from . import adaptive
    from . import settings as S
    cfg = cfg if cfg is not None else S.load()
    eff = adaptive.effective_cfg(cfg)
    return _flatten({k: eff.get(k) for k in WATCH_SECTIONS})


def diff(old: dict, new: dict) -> list[list]:
    keys = sorted(set(old) | set(new))
    return [[k, old.get(k), new.get(k)] for k in keys if old.get(k) != new.get(k)]


def _mtimes() -> dict:
    out = {}
    for name in RELOADABLE:
        m = sys.modules.get(name)
        f = getattr(m, "__file__", None) if m else None
        if f and os.path.exists(f):
            out[name] = os.path.getmtime(f)
    return out


def _rebind(name: str, old: dict, new_mod) -> int:
    """把其它 qtw 模块里绑定到旧模块对象（函数 / 类 / 常量字典）的名字换成新对象。返回替换个数。"""
    n = 0
    for mname, m in list(sys.modules.items()):
        if not mname.startswith("qtw") or m is None or mname == name:
            continue
        d = getattr(m, "__dict__", None)
        if not d:
            continue
        for attr, val in list(d.items()):
            if attr.startswith("__"):
                continue
            ov = old.get(attr)
            if ov is None or val is not ov or not hasattr(new_mod, attr):
                continue
            if callable(val) or isinstance(val, (dict, list, tuple)):
                setattr(m, attr, getattr(new_mod, attr))
                n += 1
    return n


def reload_module(name: str) -> dict:
    """安全重载一个模块。失败时恢复旧版本。返回 {"ok", "module", "error", "rebound"}。"""
    mod = sys.modules.get(name)
    if mod is None:
        return {"ok": False, "module": name, "error": "模块未加载", "rebound": 0}
    path = Path(mod.__file__)
    snap = dict(mod.__dict__)
    try:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")  # 语法错误：不动旧模块
    except SyntaxError as e:
        return {"ok": False, "module": name, "error": f"语法错误（继续用上一版）：{e}", "rebound": 0}
    try:
        try:  # 同一秒内改动且文件大小不变时 .pyc 会被误判为最新：先删掉缓存的字节码
            import importlib.util
            os.remove(importlib.util.cache_from_source(str(path)))
        except OSError:
            pass
        importlib.invalidate_caches()
        new = importlib.reload(mod)
        lost = [a for a in PRESERVE.get(name, ()) if a in snap and getattr(new, a, None) is not snap[a]]
        for attr in PRESERVE.get(name, ()):
            if attr in snap:
                setattr(new, attr, snap[attr])
        if name == "qtw.engine" and lost:  # 账本 / 锁被模块代码重建过 → 新代码不安全，整体回退
            raise RuntimeError(f"运行状态被重建：{', '.join(lost)}（engine 的状态名需用 globals().get 沿用）")
        missing = [a for a in RELOADABLE.get(name, ()) if not hasattr(new, a)]
        if missing:
            raise RuntimeError(f"缺少必需的函数 / 常量：{', '.join(missing)}")
        if name == "qtw.settings":
            new.validate(new._merge(new.DEFAULTS, {}))  # 默认值本身必须能通过校验
    except Exception as e:  # noqa: BLE001 —— 任何错误都回退到上一版
        mod.__dict__.clear()
        mod.__dict__.update(snap)
        sys.modules[name] = mod
        return {"ok": False, "module": name, "error": f"重载失败（已回退上一版）：{type(e).__name__}: {e}"[:400], "rebound": 0}
    n = _rebind(name, snap, new)
    return {"ok": True, "module": name, "error": "", "rebound": n}


def check_once(kick: bool = True) -> dict:
    """比对一次参数与代码文件；有变化时记录并（可选）唤醒 worker。返回本次结果。"""
    from . import adaptive
    from . import logtable as LT
    from .timeutil import iso, utcnow
    out = {"param_changes": [], "reloads": []}
    with _lock:
        # 1) 代码文件
        mt = _mtimes()
        if not _snap["mtimes"]:
            _snap["mtimes"] = mt
        # 新纳入热加载的模块（例如本文件升级后才加入 RELOADABLE）首次出现：以当前修改时间为基线，不立即重载
        for n, t in mt.items():
            _snap["mtimes"].setdefault(n, t)
        order = list(RELOADABLE)
        changed = sorted((n for n, t in mt.items() if _snap["mtimes"].get(n) != t), key=order.index)
        if changed:
            try:
                from .engine import CYCLE_LOCK
            except Exception:  # noqa: BLE001
                CYCLE_LOCK = threading.RLock()
            with CYCLE_LOCK:  # 不在交易周期中途换函数
                for n in changed:
                    r = reload_module(n)
                    out["reloads"].append(r)
                    if r["ok"]:
                        _reload_failed.pop(n, None)
                    else:
                        _reload_failed[n] = r["error"]
                    _snap["mtimes"][n] = mt[n]
            rows = [[r["module"], "成功" if r["ok"] else "失败（回退上一版）", r["rebound"], r["error"]] for r in out["reloads"]]
            log.info("%s", LT.block("策略代码热加载", ["模块", "结果", "重绑定", "错误"], rows))
            _state.update(last_reload={"time": iso(utcnow()), "rows": rows}, reloads=_state["reloads"] + 1)
            if any(not r["ok"] for r in out["reloads"]):
                _state["last_error"] = "；".join(r["error"] for r in out["reloads"] if not r["ok"])[:400]
            try:
                adaptive.log_change("code_reload", rows)
            except Exception:  # noqa: BLE001
                pass
        # 2) 参数
        try:
            snap = params_snapshot()
        except Exception as e:  # noqa: BLE001
            _state["last_error"] = f"读取设置失败：{e}"[:300]
            return out
        if _snap["params"] is None:
            _snap["params"] = snap
        else:
            d = diff(_snap["params"], snap)
            if d:
                out["param_changes"] = d
                _snap["params"] = snap
                log.info("%s", LT.block("策略参数热加载（下一周期 / 立即生效，持仓保留原止损）", ["参数", "旧值", "新值"],
                                        [[k, json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False)] for k, a, b in d]))
                _state.update(last_change={"time": iso(utcnow()), "rows": d}, changes=_state["changes"] + 1)
                try:
                    adaptive.log_change("settings", d)
                except Exception:  # noqa: BLE001
                    pass
        _state["last_check"] = iso(utcnow())
    if kick and (out["param_changes"] or any(r["ok"] for r in out["reloads"])):
        try:
            from . import realtime, worker
            realtime.invalidate_cfg()
            worker.kick("hot_reload")
        except Exception:  # noqa: BLE001
            pass
    return out


def _qtw_module_files() -> dict:
    out = {}
    for name, m in list(sys.modules.items()):
        if not name.startswith("qtw") or m is None:
            continue
        f = getattr(m, "__file__", None)
        if not f or not f.endswith(".py"):
            continue
        try:
            out[name] = (f, os.path.getmtime(f))
        except OSError:
            continue
    return out


def snapshot_boot() -> None:
    """记录本进程已加载的全部 qtw 模块文件的修改时间（启动时调用）。"""
    for name, (_f, mt) in _qtw_module_files().items():
        _boot_mtimes.setdefault(name, mt)


def stale_modules() -> list[dict]:
    """改过但热加载不覆盖的模块（engine / paper / app 等）：磁盘上的新代码要重启进程才生效。

    只读检查，不重载、不重启、不碰账本。RELOADABLE 里的模块由 check_once 自动重载，不算在内。
    """
    from .timeutil import iso
    from datetime import datetime, timezone
    out = []
    for name, (f, mt) in sorted(_qtw_module_files().items()):
        b = _boot_mtimes.setdefault(name, mt)
        if name in RELOADABLE and name in _reload_failed:  # 可热加载但新版本重载失败：进程仍在跑上一版
            out.append({"module": name, "file": os.path.basename(f), "error": _reload_failed[name],
                        "changed_at": iso(datetime.fromtimestamp(mt, tz=timezone.utc))})
            continue
        if name in RELOADABLE or mt <= b:
            continue
        out.append({"module": name, "file": os.path.basename(f),
                    "changed_at": iso(datetime.fromtimestamp(mt, tz=timezone.utc))})
        if name not in _stale_warned:
            _stale_warned.add(name)
            log.warning("代码已更新但不可热加载：%s（%s）—— 需重启本实例才生效（账本 / 持仓从 SQLite 恢复）", name, os.path.basename(f))
    return out


def _loop():
    from . import settings as S
    while not _stop.is_set():
        try:
            if S.load()["strategy"].get("hot_reload", True):
                check_once()
        except Exception as e:  # noqa: BLE001
            _state["last_error"] = str(e)[:300]
            log.warning("热加载检查失败：%s", e)
        _stop.wait(POLL_SEC)
    _state["running"] = False


def start() -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    snapshot_boot()
    _state["running"] = True
    _thread = threading.Thread(target=_loop, name="qtw-hotreload", daemon=True)
    _thread.start()


def stop(timeout: float = 3.0) -> None:
    _stop.set()
    t = _thread
    if t and t.is_alive():
        t.join(timeout=timeout)
    _state["running"] = False


def status() -> dict:
    try:
        stale = stale_modules()
    except Exception:  # noqa: BLE001
        stale = []
    return {**_state, "poll_sec": POLL_SEC, "modules": list(RELOADABLE), "engine_hot_reload": "qtw.engine" in RELOADABLE,
            "restart_needed": bool(stale), "stale_modules": stale}
