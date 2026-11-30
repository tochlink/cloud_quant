"""engine / 入场闸门 / 热加载自身 可在运行中热加载（2026-11-30 kean t94u：代码改动不重启就生效）。

在临时目录里的包副本 + 独立子进程中验证，不碰仓库文件、不碰任何运行中的实例 / 账本：
* 改 engine.py → ≤ 一次 check_once 生效；账本对象 _BOOK、CYCLE_LOCK、_BOOK_LOCK、_MARK、_ALIVE 仍是同一对象；
* 语法错误 / 运行状态被重建 → 回退上一版，账本不变，stale_modules 标出失败模块；
* 闸门模块重载保留 _LOCK；hotreload 自身重载保留计数与快照；QTW_HOT_RELOAD_ENGINE=0 时 engine 不在热加载范围。
"""
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = textwrap.dedent(r'''
    import os, sys, time
    from pathlib import Path
    from qtw import settings as S, engine, hotreload as H, lending
    pkg = Path(engine.__file__).parent
    cfg = S.load()
    bk = engine.book(cfg)
    ids = {k: id(getattr(engine, k)) for k in ("_BOOK", "_BOOK_LOCK", "CYCLE_LOCK", "_MARK", "_ALIVE")}
    lock_id = id(lending._LOCK)
    H.snapshot_boot()
    H.check_once(kick=False)  # 基线

    def bump(p, extra):
        t = os.path.getmtime(p)
        p.write_text(p.read_text(encoding="utf-8") + extra, encoding="utf-8")
        os.utime(p, (t + 10, t + 10))

    if os.environ.get("QTW_HOT_RELOAD_ENGINE") == "0":
        assert "qtw.engine" not in H.RELOADABLE and "qtw.strategy" in H.RELOADABLE
        print("ENGINE_OFF_OK"); sys.exit(0)

    eng = pkg / "engine.py"
    good = eng.read_text(encoding="utf-8")
    bump(eng, "\nHOT_MARKER = 1\n")
    r = H.check_once(kick=False)
    assert [x["module"] for x in r["reloads"]] == ["qtw.engine"] and r["reloads"][0]["ok"], r
    assert engine.HOT_MARKER == 1
    assert {k: id(getattr(engine, k)) for k in ids} == ids, "运行状态被重建"
    assert engine.book() is bk
    print("ENGINE_RELOAD_OK")

    bump(eng, "\ndef broken(:\n")  # 语法错误 → 继续用上一版
    r = H.check_once(kick=False)
    assert not r["reloads"][0]["ok"] and "语法错误" in r["reloads"][0]["error"], r
    assert engine.HOT_MARKER == 1 and engine.book() is bk
    assert "qtw.engine" in [m["module"] for m in H.stale_modules()]
    print("SYNTAX_ROLLBACK_OK")

    eng.write_text(good + "\nHOT_MARKER = 2\n_BOOK = None\n", encoding="utf-8")  # 新代码重建账本 → 回退
    t = os.path.getmtime(eng); os.utime(eng, (t + 20, t + 20))
    r = H.check_once(kick=False)
    assert not r["reloads"][0]["ok"] and "_BOOK" in r["reloads"][0]["error"], r
    assert engine.HOT_MARKER == 1 and engine._BOOK is bk
    print("STATE_ROLLBACK_OK")

    eng.write_text(good + "\nHOT_MARKER = 3\n", encoding="utf-8")
    t = os.path.getmtime(eng); os.utime(eng, (t + 30, t + 30))
    r = H.check_once(kick=False)
    assert r["reloads"][0]["ok"] and engine.HOT_MARKER == 3 and engine._BOOK is bk
    assert "qtw.engine" not in [m["module"] for m in H.stale_modules()]
    print("RECOVER_OK")

    bump(pkg / "lending.py", "\nHOT_MARKER = 1\n")
    r = H.check_once(kick=False)
    assert r["reloads"][0]["ok"] and lending.HOT_MARKER == 1 and id(lending._LOCK) == lock_id
    print("GATE_RELOAD_OK")

    n0 = H._state["reloads"]; snap0 = H._snap
    bump(pkg / "hotreload.py", "\nHOT_MARKER = 1\n")
    r = H.check_once(kick=False)
    assert r["reloads"][0]["module"] == "qtw.hotreload" and r["reloads"][0]["ok"], r
    assert H.HOT_MARKER == 1 and H._snap is snap0 and H._state["reloads"] == n0 + 1
    print("SELF_RELOAD_OK")
''')


def _run(tmp_path, extra_env=None):
    shutil.copytree(ROOT / "qtw", tmp_path / "qtw", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "data").mkdir()
    (tmp_path / "out").mkdir()
    env = {**os.environ, "PYTHONPATH": str(tmp_path), "QTW_DATA_DIR": str(tmp_path / "data"),
           "QTW_OUTPUT_DIR": str(tmp_path / "out"), "QTW_ALLOW_LIVE_ORDERS": "0", "PYTHONDONTWRITEBYTECODE": "1",
           **(extra_env or {})}
    return subprocess.run([sys.executable, "-c", SCRIPT], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=180)


def test_engine_gate_and_self_hot_reload(tmp_path):
    p = _run(tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    for tag in ("ENGINE_RELOAD_OK", "SYNTAX_ROLLBACK_OK", "STATE_ROLLBACK_OK", "RECOVER_OK", "GATE_RELOAD_OK", "SELF_RELOAD_OK"):
        assert tag in p.stdout, p.stdout + p.stderr


def test_engine_hot_reload_can_be_disabled(tmp_path):
    p = _run(tmp_path, {"QTW_HOT_RELOAD_ENGINE": "0"})
    assert p.returncode == 0, p.stdout + p.stderr
    assert "ENGINE_OFF_OK" in p.stdout
