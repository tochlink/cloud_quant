"""FRED WLCFLPCL 下载：UA 轮换 / 重试 / 备用地址 / 失败时保留已有好缓存。"""
import numpy as np  # noqa: F401

from qtw import backstop_gate as G


def test_download_retries_fallback_and_keeps_last_good(monkeypatch, tmp_path):
    import urllib.request as U
    monkeypatch.setattr(G.time, "sleep", lambda *_: None)
    calls = []

    class R:
        def __init__(s, b): s.b = b
        def read(s): return s.b
        def __enter__(s): return s
        def __exit__(s, *a): return False

    def fake(req, timeout=0):
        calls.append(req.full_url)
        if len(calls) < 4:  # 第一个地址 3 次超时，第二个地址成功
            raise TimeoutError("timed out")
        return R(b"observation_date,WLCFLPCL\n2026-11-11,9268\n2026-11-18,9055\n")
    monkeypatch.setattr(U, "urlopen", fake)
    d = G._download()
    assert len(calls) == 4 and calls[3] == G.URLS[1] and len(d) == 2

    # 全部失败 → 不覆盖已有好缓存
    monkeypatch.setattr(G, "DATA_DIR", tmp_path)
    G._write_cache({1: 5.0, 2: 6.0})
    G._MEM.clear()
    monkeypatch.setattr(U, "urlopen", lambda *a, **k: (_ for _ in ()).throw(TimeoutError("x")))
    ks, vs = G.series(force=True)
    assert list(ks) == [1, 2] and G._read_cache() == {1: 5.0, 2: 6.0} and "x" in G.last_error()
    G._MEM.clear()
