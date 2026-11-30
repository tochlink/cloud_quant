"""纸面前向检验实例用环境变量 QTW_ADAPTIVE_SIZE 强制趋势强度仓位乘子（默认不设 = 保持已保存设置 / 默认 off）。"""
from qtw import settings as S


def test_env_absent_keeps_default(monkeypatch):
    monkeypatch.delenv("QTW_ADAPTIVE_SIZE", raising=False)
    assert S.DEFAULTS["strategy"]["adaptive_size_mode"] == "off"
    assert S.load()["strategy"]["adaptive_size_mode"] == S.load()["strategy"]["adaptive_size_mode"]


def test_env_forces_adx(monkeypatch):
    monkeypatch.setenv("QTW_ADAPTIVE_SIZE", "adx,0.25,1.25")
    st = S.load()["strategy"]
    assert (st["adaptive_size_mode"], st["adaptive_size_lo"], st["adaptive_size_hi"]) == ("adx", 0.25, 1.25)
    S.validate(S.load())  # 校验通过


def test_env_bad_values_ignored(monkeypatch):
    monkeypatch.delenv("QTW_ADAPTIVE_SIZE", raising=False)
    base = S.load()["strategy"]["adaptive_size_mode"]
    for bad in ("adx,0.25", "kelly,0.5,1", "adx,x,1", "adx,1.5,1.0", "adx,0.05,1.0", "adx,0.5,3"):
        monkeypatch.setenv("QTW_ADAPTIVE_SIZE", bad)
        assert S.load()["strategy"]["adaptive_size_mode"] == base
