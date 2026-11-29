from qtw import dipcombo as DC


def test_combine_weights_and_missing_leg():
    r = DC.combine(1100.0, 1000.0, 990.0, 1000.0, 0.5)
    assert abs(r["equity"] - (1000 * (1 + 0.05 - 0.01))) < 1e-9
    assert abs(r["contrib_a_usdt"] - 50.0) < 1e-9 and abs(r["contrib_b_usdt"] + 10.0) < 1e-9
    r = DC.combine(None, None, 1020.0, 1000.0, 0.5)  # 缺 #14 本：按 0 收益，不编造
    assert abs(r["equity"] - 1020.0) < 1e-9


def test_default_off_returns_params_only(monkeypatch):
    monkeypatch.delenv("QTW_SHADOW_DIPCOMBO", raising=False)
    s = DC.status()
    assert s["enabled"] is False and s["read_only"] is True and "equity" not in s
    assert s["params"]["w_a"] == 0.5


def test_weight_env_clamped(monkeypatch):
    monkeypatch.setenv("QTW_DIPCOMBO_WA", "9")
    assert DC.weight_a() == 2.0
    monkeypatch.setenv("QTW_DIPCOMBO_WA", "bad")
    assert DC.weight_a() == 0.5
