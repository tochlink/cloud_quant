"""#21 binance_margin_add_short_1h 影子：杠杆新增公告标题 / 正文解析与研究 parse.py 一致、入场 / 离场逻辑（全部离线，不访问网络）。"""
import json
import os

from qtw import marginadd_shadow as M

H = 3600 * 1000
REL = 1_795_154_412_166
BODY = ("Fellow Binancians, Binance Margin will list BTC/U and LTC/USD1 trading pairs on Cross Margin at 2026-01-20 08:00:00 (UTC). "
        "Isolated Margin Pairs: XPL/USDT, RE/USDC, 1000PEPE/USDT, BTC/USDT")


def art(i, title, rel=REL, body=BODY):
    a = {"id": i, "title": title, "releaseDate": rel, "code": f"c{i}"}
    if body is not None:
        a["body"] = body
    return a


def test_title_filter():
    assert M.is_margin_add("Binance Margin Will Add New Pairs - 2026-06-30")
    assert M.is_margin_add("Binance Adds Ondo (ONDO), Big Time (BIGTIME), and Virtuals Protocol (VIRTUAL) on Earn, Buy Crypto, Convert & Margin")
    assert M.is_margin_add("Binance Margin Adds New USDC Pairs")
    for t in ("Binance Margin Will Delist ARDR on 2026-03-12", "Notice of Removal of Margin Trading Pairs - 2026-06-05",
              "Binance Futures Will Launch USDⓈ-M XPL Perpetual Contract", "Binance Will List Foo (FOO)"):
        assert not M.is_margin_add(t)


def test_parse_body_bases():
    assert M.parse_body(BODY) == ["LTC", "XPL", "RE", "PEPE"]
    assert M.parse_title("Binance Margin Will Add New Pairs - 2026-01-20", None) is None  # 正文未取到 → 等下次
    assert M.parse_title("Binance Will Delist COS on 2026-06-19", None) == []


def test_body_text_tree_and_html():
    tree = {"node": "root", "child": [{"node": "text", "text": "Cross Margin Pairs : AEVO/USDC,"},
                                      {"node": "text", "text": "ME/USDC &amp; X"}]}
    assert M.body_text(json.dumps(tree)) == "Cross Margin Pairs : AEVO/USDC, ME/USDC & X"
    assert M.body_text("<p>TAO/USDT</p>").strip() == "TAO/USDT"


def _resolve(c, rel):
    return None if c == "RE" else ("okx", f"{c}USDT")


def test_entry_wait_body_then_open_equal_weight():
    b = M.new_book()
    px = {"LTCUSDT": 100.0, "XPLUSDT": 0.5, "PEPEUSDT": 0.00001}
    a = art(1, "Binance Margin Will Add New Pairs - 2026-06-30", body=None)
    out = M.step_entries(b, [a], REL + 2 * 60_000, _resolve, lambda v, s: px[s])
    assert out["wait"] == ["1"] and not b["positions"]
    out = M.step_entries(b, [art(1, "Binance Margin Will Add New Pairs - 2026-06-30")], REL + 30_000, _resolve, lambda v, s: px[s])
    assert out["wait"] == ["1"] and not b["positions"]  # 未到 release+60s
    out = M.step_entries(b, [art(1, "Binance Margin Will Add New Pairs - 2026-06-30")], REL + 120_000, _resolve, lambda v, s: px[s])
    assert sorted(b["positions"]) == ["LTCUSDT", "PEPEUSDT", "XPLUSDT"]
    per = 0.2 * 1000.0 / 3
    for p in b["positions"].values():
        assert p["side"] == "short" and abs(p["notional"] - per) < 1e-9
    assert ["RE", "OKX / Gate 无上线 ≥24h 的 USDT 永续"] in out["skip"]
    # 同一公告不重复
    out2 = M.step_entries(b, [art(1, "Binance Margin Will Add New Pairs - 2026-06-30")], REL + 600_000, _resolve, lambda v, s: px[s])
    assert not out2["open"]


def test_stale_not_opened_and_exit_pnl():
    b = M.new_book()
    out = M.step_entries(b, [art(2, "Binance Margin Will Add New Pairs - 2026-06-30")], REL + 3 * H, _resolve, lambda v, s: 1.0)
    assert out["stale"] and not b["positions"]
    b = M.new_book()
    M.step_entries(b, [art(3, "Binance Margin Will Add New Pairs - 2026-06-30", body="X: TAO/USDT")], REL + 120_000, _resolve,
                   lambda v, s: 100.0)
    p = b["positions"]["TAOUSDT"]
    assert not M.step_exits(b, REL + 120_000 + 23 * H, lambda v, s: 90.0)
    rows = M.step_exits(b, REL + 120_000 + 24 * H + 1, lambda v, s: 90.0)
    assert rows and not b["positions"]
    t = b["trades"][-1]
    exp = p["qty"] * 10.0 - p["qty"] * 90.0 * M.FEE_RATE - p["fee_in"]
    assert abs(t["pnl_usdt"] - exp) < 1e-9


def test_default_off(monkeypatch):
    monkeypatch.delenv("QTW_SHADOW_MARGINADD", raising=False)
    assert not M.enabled() and not M.start()
    monkeypatch.setenv("QTW_SHADOW_MARGINADD", "1")
    monkeypatch.setenv("QTW_FORBID_LIVE", "1")
    assert not M.enabled()


def test_research_parse_agrees_on_official_bodies(monkeypatch):
    fn = "/workspace/scratch/bnbmargin1h/events_parsed.csv"
    if not os.path.exists(fn):
        return
    import csv
    import sys
    sys.path.insert(0, "/workspace/scratch/bnbmargin1h")
    monkeypatch.chdir("/workspace/scratch/bnbmargin1h")
    from body import load  # noqa: E402
    ev = {}
    for r in csv.DictReader(open(fn)):
        if r["event_type"] == "m_add":
            ev.setdefault(r["ann_id"], []).append(r["coin"])
    bodies = {m["code"]: (t, b) for _ms, t, b, m in load()}
    checked = 0
    for code, coins in ev.items():
        t, b = bodies[code]
        got = M.parse_title(t, b)
        assert set(coins) <= set(got), (t, coins, got)  # 研究另外排除了 30 天内现货下架币
        checked += 1
    assert checked > 50
