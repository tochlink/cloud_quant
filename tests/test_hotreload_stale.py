"""Non-hot-reloadable modules changed on disk after start must be flagged (restart needed), read-only."""
import os
import sys
import types

from qtw import hotreload as H


def _fake_mod(tmp_path, name, body="X = 1\n"):
    f = tmp_path / (name.split(".")[-1] + ".py")
    f.write_text(body)
    m = types.ModuleType(name)
    m.__file__ = str(f)
    sys.modules[name] = m
    return f


def test_stale_flags_non_reloadable_change_only(tmp_path, monkeypatch):
    f_eng = _fake_mod(tmp_path, "qtw._fake_engine_x")
    f_rel = _fake_mod(tmp_path, "qtw._fake_strategy_x")
    monkeypatch.setitem(H.RELOADABLE, "qtw._fake_strategy_x", ())
    try:
        os.utime(f_eng, (1_000_000, 1_000_000))
        os.utime(f_rel, (1_000_000, 1_000_000))
        H._boot_mtimes.pop("qtw._fake_engine_x", None)
        H._boot_mtimes.pop("qtw._fake_strategy_x", None)
        H.snapshot_boot()
        assert not [m for m in H.stale_modules() if m["module"].startswith("qtw._fake_")]
        os.utime(f_eng, (2_000_000, 2_000_000))
        os.utime(f_rel, (2_000_000, 2_000_000))
        st = [m for m in H.stale_modules() if m["module"].startswith("qtw._fake_")]
        assert [m["module"] for m in st] == ["qtw._fake_engine_x"]  # reloadable one is handled by hot reload
        assert st[0]["file"] == "_fake_engine_x.py" and st[0]["changed_at"]
        s = H.status()
        assert s["restart_needed"] is True
        assert "qtw._fake_engine_x" in [m["module"] for m in s["stale_modules"]]
    finally:
        for n in ("qtw._fake_engine_x", "qtw._fake_strategy_x"):
            sys.modules.pop(n, None)
            H._boot_mtimes.pop(n, None)
            H._stale_warned.discard(n)


def test_lazy_module_first_seen_is_baseline(tmp_path):
    f = _fake_mod(tmp_path, "qtw._fake_lazy_x")
    try:
        H._boot_mtimes.pop("qtw._fake_lazy_x", None)
        assert not [m for m in H.stale_modules() if m["module"] == "qtw._fake_lazy_x"]
        os.utime(f, (os.path.getmtime(f) + 100,) * 2)
        assert [m["module"] for m in H.stale_modules() if m["module"] == "qtw._fake_lazy_x"] == ["qtw._fake_lazy_x"]
    finally:
        sys.modules.pop("qtw._fake_lazy_x", None)
        H._boot_mtimes.pop("qtw._fake_lazy_x", None)
        H._stale_warned.discard("qtw._fake_lazy_x")
