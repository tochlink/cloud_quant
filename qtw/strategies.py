"""多策略注册表（v7）。

每套策略 = id、中文名、说明、参数、信号函数（只用已收盘 K 线，第 t 根收盘信号 → 第 t+1 根开盘成交，无前视），
执行 / ATR 止损 / 仓位 / 分市场费率全部复用 backtest.run_backtest（多单现货、空单 USDT 永续）。
策略 #1（ma_trend）就是现有默认双均线，不传 signals，结果与原回测逐字节相同。

参数一律事先按文献常用值选定（见 docs/STRATEGY_FORMULAS.md「多策略」一节），不在 2026-03-05 之后的数据上调参。
状态（采用 / 观察 / 淘汰）由 output/research_multi_strategy_*.csv 的事先声明规则得出，写在 VERDICTS 里；
只有「采用 / 观察」的策略可以进影子纸面子账本（qtw.shadow），绝不影响默认 1000U 账本与实盘闸门。
"""
from __future__ import annotations

import copy
import warnings

import numpy as np
import pandas as pd

from . import backtest as B


# ---------- 通用小工具（只用已收盘数据） ----------
def _c(df):
    return df["close"].astype(float)


def _day_close_mask(df) -> np.ndarray:
    """该根 K 线收盘时刻是否为 UTC 00:00（日线收盘）。"""
    ct = pd.to_datetime(df["close_time"], utc=True)
    return ((ct.dt.hour == 0) & (ct.dt.minute == 0)).to_numpy()


def _hold_between(raw: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """只在 mask 为 True 的根更新信号，其余根沿用上一次的值（如每日 / 每周换仓）。"""
    out = np.zeros(len(raw), dtype=int)
    cur = 0
    for i in range(len(raw)):
        if mask[i]:
            cur = int(raw[i])
        out[i] = cur
    return out


def rsi(close: pd.Series, n: int) -> pd.Series:
    """Wilder RSI。"""
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = up / dn.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


# ---------- 信号函数：f(ind, idx, syms, p) -> {sym: np.ndarray[int]} ----------
def sig_donchian(ind, idx, syms, p):
    """唐奇安通道突破（海龟系统思路）：收盘 > 前 N 根最高价 → 多；收盘 < 前 N 根最低价 → 空；
    多单在收盘 < 前 M 根最低价时离场，空单在收盘 > 前 M 根最高价时离场（M < N，有状态）。"""
    N, M = int(p["entry_n"]), int(p["exit_n"])
    out = {}
    for s in syms:
        d = ind["spot"][s]
        c, h, lo = _c(d).to_numpy(), d["high"].astype(float), d["low"].astype(float)
        hn, ln = h.rolling(N).max().shift(1).to_numpy(), lo.rolling(N).min().shift(1).to_numpy()
        hm, lm = h.rolling(M).max().shift(1).to_numpy(), lo.rolling(M).min().shift(1).to_numpy()
        st = np.zeros(len(c), dtype=int)
        cur = 0
        for i in range(len(c)):
            if not (hn[i] == hn[i]):
                cur = 0
            elif cur == 1 and c[i] < lm[i]:
                cur = -1 if c[i] < ln[i] else 0
            elif cur == -1 and c[i] > hm[i]:
                cur = 1 if c[i] > hn[i] else 0
            elif cur == 0:
                cur = 1 if c[i] > hn[i] else (-1 if c[i] < ln[i] else 0)
            st[i] = cur
        out[s] = st
    return out


def sig_tsmom(ind, idx, syms, p):
    """时序动量（Moskowitz-Ooi-Pedersen 2012；加密货币 1–8 周动量见 Liu-Tsyvinski 2021）：
    多个回看期收益的符号投票，>0 做多、<0 做空；只在日线收盘时更新（日频换仓）。仓位按单币波动率封顶缩放。"""
    lbs = [int(x) for x in p["lookbacks"]]
    out = {}
    for s in syms:
        d = ind["spot"][s]
        c = _c(d)
        votes = sum(np.sign(c / c.shift(n) - 1).fillna(0).to_numpy() for n in lbs)
        ready = ~c.shift(max(lbs)).isna().to_numpy()
        raw = np.where(ready, np.sign(votes), 0).astype(int)
        out[s] = _hold_between(raw, _day_close_mask(d))
    return out


def sig_xsmom(ind, idx, syms, p):
    """横截面动量轮动：每 rebalance_days 天（日线收盘）按过去 lookback 根收益给 8 个币排序，
    做多前 top 名（现货），做空后 top 名（永续），其余空仓。"""
    lb, top, every = int(p["lookback"]), int(p["top"]), int(p["rebalance_days"])
    C = pd.DataFrame({s: _c(ind["spot"][s]).to_numpy() for s in syms})
    R = C / C.shift(lb) - 1
    dm = _day_close_mask(ind["spot"][syms[0]])
    ct = pd.to_datetime(ind["spot"][syms[0]]["close_time"], utc=True)
    day_no = (ct.astype("int64") // 86_400_000_000_000 if ct.dt.unit == "ns" else ct.dt.as_unit("ns").astype("int64") // 86_400_000_000_000).to_numpy()
    reb = dm & (day_no % every == 0)  # 按 UTC 纪元日编号对齐，任何数据起点都在同一天换仓
    raw = {s: np.zeros(len(C), dtype=int) for s in syms}
    for i in np.where(reb)[0]:
        r = R.iloc[i].dropna()
        if len(r) < 2 * top:
            continue
        o = r.sort_values()
        for s in o.index[-top:]:
            raw[s][i] = 1
        for s in o.index[:top]:
            raw[s][i] = -1
    return {s: _hold_between(raw[s], reb) for s in syms}


def sig_meanrev(ind, idx, syms, p):
    """短线均值回归（布林带 + RSI）：收盘跌破下轨且 RSI < lo → 多，回到中轨离场；
    收盘升破上轨且 RSI > hi → 空，回到中轨离场；最多持有 max_hold 根。"""
    n, k, rn, lo_, hi_, mh = int(p["bb_n"]), float(p["bb_k"]), int(p["rsi_n"]), float(p["rsi_lo"]), float(p["rsi_hi"]), int(p["max_hold"])
    out = {}
    for s in syms:
        d = ind["spot"][s]
        c = _c(d)
        m, sd = c.rolling(n).mean(), c.rolling(n).std()
        up, dn = (m + k * sd).to_numpy(), (m - k * sd).to_numpy()
        mid, r, cv = m.to_numpy(), rsi(c, rn).to_numpy(), c.to_numpy()
        st = np.zeros(len(cv), dtype=int)
        cur, held = 0, 0
        for i in range(len(cv)):
            if not (mid[i] == mid[i]):
                cur = 0
            elif cur == 1 and (cv[i] >= mid[i] or held >= mh):
                cur = 0
            elif cur == -1 and (cv[i] <= mid[i] or held >= mh):
                cur = 0
            elif cur == 0:
                cur = 1 if (cv[i] < dn[i] and r[i] < lo_) else (-1 if (cv[i] > up[i] and r[i] > hi_) else 0)
                held = 0
            held = held + 1 if cur else 0
            st[i] = cur
        out[s] = st
    return out


def sig_daily_4h(ind, idx, syms, p):
    """日线定方向 + 4h 择时：日线（UTC 收盘）SMA(fast_d) > SMA(slow_d) 为多头环境、反之空头环境；
    多头环境里 4h RSI 从 rsi_lo 下方回升穿越时入场做多（回调买入），空头环境里 RSI 从 rsi_hi 上方回落时做空；
    日线方向改变即离场（有状态）。"""
    fd, sd_, rn, lo_, hi_ = int(p["fast_d"]), int(p["slow_d"]), int(p["rsi_n"]), float(p["rsi_lo"]), float(p["rsi_hi"])
    out = {}
    for s in syms:
        d = ind["spot"][s]
        c = _c(d)
        dm = _day_close_mask(d)
        dc = c[dm]
        dirn = pd.Series(np.where(dc.rolling(fd).mean() > dc.rolling(sd_).mean(), 1, -1), index=dc.index)
        dirn[dc.rolling(sd_).mean().isna()] = 0
        dirv = dirn.reindex(c.index).ffill().fillna(0).astype(int).to_numpy()
        r = rsi(c, rn).to_numpy()
        st = np.zeros(len(c), dtype=int)
        cur = 0
        for i in range(1, len(c)):
            if dirv[i] == 0 or (cur and cur != dirv[i]):
                cur = 0
            if cur == 0:
                if dirv[i] == 1 and r[i - 1] < lo_ <= r[i]:
                    cur = 1
                elif dirv[i] == -1 and r[i - 1] > hi_ >= r[i]:
                    cur = -1
            st[i] = cur
        out[s] = st
    return out


def sig_capitulation(ind, idx, syms, p):
    """全市场急跌投降反弹（短线，1h）：第 i 根收盘时篮子（交易池等权）L 根对数收益均值 ≤ −X、且至少 ceil(b×n) 个币下跌 → 事件；
    事件后 H 根内全部币做多（第 i+1 根开盘入场，持有 H 根后信号归零离场），持仓期内不重复触发。用永续收盘（无则现货）。"""
    L, X, H, br = int(p["lookback"]), float(p["drop"]), int(p["hold"]), float(p["breadth"])
    src = ind.get("perp") or ind["spot"]
    C = np.column_stack([src[s]["close"].astype(float).to_numpy() if s in src else _c(ind["spot"][s]).to_numpy() for s in syms])
    n = len(C)
    R = np.full_like(C, np.nan)
    if n > L:
        R[L:] = np.log(C[L:]) - np.log(C[:-L])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        b = np.nanmean(R, axis=1)
    need = int(np.ceil(br * len(syms)))
    ev = (b <= -X) & ((R < 0).sum(axis=1) >= need)
    st = np.zeros(n, dtype=int)
    i = 0
    while i < n:
        if ev[i]:
            st[i:min(n, i + H)] = 1
            i += H
        else:
            i += 1
    return {s: st.copy() for s in syms}


def sig_thick_hour_shock_fade(ind, idx, syms, p):
    """#24 热时段季节性冲击反转（短线，1h，逐币）：用永续已收盘 1h K 线。
    r_i = ln(C_i / C_{i−1})；scale_i = 前 W 周同一周内小时（i−168k，k=1..W）|r| 的均值（有效 ≥ min_weeks 周）；z = r_i / scale_i；
    rel_i = 同一周内小时前 W 周成交量中位数 / 前 vol_window 根（截至 i−1）全部成交量中位数（至少 vol_min 根）。
    事件：|z| ≥ k 且 rel ≥ 1/tau（结构性「热」时段，如美股开盘 / 美国数据时段）→ 反向（fade，d = −sign(r_i)），
    第 i+1 根开盘入场，持有 H 根（第 i+1+H 根开盘离场）；同币持仓期内不重复触发（下一次最早在 i+1+H）。
    时间轴按连续 1h 根计（与研究 scratch/thinhour1h/run.py 相同：同周内小时 = 往前 168 根的整数倍）。"""
    W, mw, tau, k, H = int(p["weeks"]), int(p["min_weeks"]), float(p["tau"]), float(p["k"]), int(p["hold"])
    vw, vmin = int(p["vol_window"]), int(p["vol_min"])
    src = ind.get("perp") or ind["spot"]
    out = {}
    for s in syms:
        d = src[s] if s in src else ind["spot"][s]
        c = d["close"].astype(float).to_numpy()
        v = d["volume"].astype(float).to_numpy() if "volume" in d else np.full(len(c), np.nan)
        n = len(c)
        st = np.zeros(n, dtype=int)
        if n < 168 * mw + 2:
            out[s] = st
            continue
        r = np.full(n, np.nan)
        with np.errstate(all="ignore"):
            r[1:] = np.log(c[1:] / c[:-1])
        a = np.abs(r)
        A = np.full((W, n), np.nan)
        V = np.full((W, n), np.nan)
        for j in range(1, W + 1):
            if 168 * j < n:
                A[j - 1, 168 * j:] = a[:-168 * j]
                V[j - 1, 168 * j:] = v[:-168 * j]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            scale = np.where(np.isfinite(A).sum(0) >= mw, np.nanmean(A, 0), np.nan)
            vslot = np.where(np.isfinite(V).sum(0) >= mw, np.nanmedian(V, 0), np.nan)
            vall = pd.Series(v).shift(1).rolling(vw, min_periods=vmin).median().to_numpy()
            z = r / np.where(scale > 0, scale, np.nan)
            rel = vslot / vall
            ev = (np.abs(z) >= k) & (rel >= 1.0 / tau)
        i = 0
        while i < n:
            if ev[i] and np.sign(r[i]) != 0:
                st[i:min(n, i + H)] = -int(np.sign(r[i]))
                i += H + 1
            else:
                i += 1
        out[s] = st
    return out


def sig_capitulation_dvol(ind, idx, syms, p):
    """#14 投降 ∪ 隐含波动冲击（短线，1h）：第 i 根收盘时满足任一 → 事件，第 i+1 根开盘等权做多全部币，持有 H 根，持仓期内不重复触发。
    ① #13 投降：篮子 L 根对数收益均值 ≤ −X 且至少 ceil(b×n) 个币下跌；
    ② Deribit 官方 DVOL（dvol_currency，默认 ETH）已收盘小时线的 W 小时 z 分数 ≥ k（z = (DVOL − 均值_W) / 标准差_W）。
    DVOL 取不到（离线 / 非时间索引）时 ② 不触发，只剩 ①，绝不补造数据。测试可用 p["_dvol_values"] 注入与 idx 对齐的真实序列。"""
    from . import dvol as DV
    L, X, br = int(p["lookback"]), float(p["drop"]), float(p["breadth"])
    H, W, k = int(p["hold"]), int(p["dvol_window"]), float(p["dvol_z"])
    src = ind.get("perp") or ind["spot"]
    C = np.column_stack([src[s]["close"].astype(float).to_numpy() if s in src else _c(ind["spot"][s]).to_numpy() for s in syms])
    n = len(C)
    R = np.full_like(C, np.nan)
    if n > L:
        R[L:] = np.log(C[L:]) - np.log(C[:-L])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        b = np.nanmean(R, axis=1)
    ev = (b <= -X) & ((R < 0).sum(axis=1) >= int(np.ceil(br * len(syms))))
    if "_dvol_values" in p:
        x = pd.Series(np.asarray(p["_dvol_values"], dtype=float))
        z = ((x - x.rolling(W).mean()) / x.rolling(W).std()).to_numpy()
    else:
        ms = DV.idx_to_ms(idx)
        z = np.full(n, np.nan)
        if ms is not None and n:
            try:
                z = DV.zscore_on(ms, DV.series(str(p.get("dvol_currency", "ETH")), start_ms=int(ms[0]) - (W + 24) * 3_600_000), W)
            except Exception:
                z = np.full(n, np.nan)
    with np.errstate(invalid="ignore"):
        ev = ev | (np.nan_to_num(z, nan=-np.inf) >= k)
    st = np.zeros(n, dtype=int)
    i = 0
    while i < n:
        if ev[i]:
            st[i:min(n, i + H)] = 1
            i += H
        else:
            i += 1
    return {s: st.copy() for s in syms}


def sig_cny_fix_basket(ind, idx, syms, p):
    """#16 人民币中间价篮子走弱冲击（短线，1h）：官方人民币汇率中间价（09:15 北京 = 01:15 UTC 公布）美元 / 欧元 / 日元三币
    Δln 均值（正 = 人民币对中间价篮子走弱）对前 L 个公布日的稳健 z ≥ k → 事件放在当天 01:00 UTC 那根 1h K 线（02:00 UTC 收盘时已公布），
    第 i+1 根开盘等权做多全部币，持有 H 根离场，持仓期内不重复触发。取不到官方中间价（离线 / 非时间索引）时不触发，绝不补造数据。
    测试可用 p["_fix_df"] 注入官方日表（date, usd100, eur100, jpy100）。"""
    from . import cnyfix as CF
    from . import dvol as DV
    L, k, H = int(p["fix_window"]), float(p["fix_z"]), int(p["hold"])
    n = len(idx)
    st = np.zeros(n, dtype=int)
    ms = DV.idx_to_ms(idx)
    if ms is None or not n:
        return {s: st.copy() for s in syms}
    try:
        df = p["_fix_df"] if "_fix_df" in p else CF.series(start_ms=int(ms[0]) - int(L * 1.6 + 30) * 86_400_000)
        ev = CF.basket_events(df, L, k)
    except Exception:
        ev = None
    if ev is None or not len(ev):
        return {s: st.copy() for s in syms}
    hit = np.isin(ms, ev.index.to_numpy(dtype="int64"))
    i = 0
    while i < n:
        if hit[i]:
            st[i:min(n, i + H)] = 1
            i += H + 1  # 与研究一致：恰好在离场根（i+H）上的新事件不接力（研究要求下一事件 ≥ 入场 + H）
        else:
            i += 1
    return {s: st.copy() for s in syms}


# 每套策略对执行层（cfg.strategy）的覆盖：候选策略一律关闭 #1 专用的趋势过滤 / BTC 体制 / 确认根数（信号自带逻辑）
_NEUTRAL = {"trend_ma": 0, "btc_regime_ma": 0, "confirm_bars": 1, "short_breaker_bars": 0, "chop_n": 0, "elder_short_gate_n": 0}

STRATEGIES: list[dict] = [
    {"id": "ma_trend", "no": 1, "name": "双均线趋势（默认）", "interval": "4h", "kind": "趋势",
     "desc": "SMA50/150 交叉定方向，趋势线 MA100 过滤入场，2×ATR14 止损，确认 2 根，BTC 低于 MA1200 不开多。多单现货、空单永续。",
     "params": {"fast_ma": 50, "slow_ma": 150, "trend_ma": 100, "atr_stop_mult": 2.0, "confirm_bars": 2, "btc_regime_ma": 1200},
     "signal": None, "overrides": {}},
    {"id": "donchian", "no": 2, "name": "唐奇安通道突破", "interval": "4h", "kind": "突破",
     "desc": "收盘突破前 55 天（330 根 4h）最高价做多、跌破最低价做空；反向突破前 20 天（120 根）通道离场。2×ATR 止损。参数为海龟系统 2 的 55/20 天（只用 2026-03-05 前数据在 5 组里选出；事先的 20/10 天整段亏损）。",
     "params": {"entry_n": 330, "exit_n": 120, "atr_stop_mult": 2.0}, "signal": sig_donchian,
     "overrides": {"atr_stop_mult": 2.0}},
    {"id": "tsmom", "no": 3, "name": "时序动量（多周期投票）", "interval": "4h", "kind": "动量",
     "desc": "7 / 30 / 60 天收益符号投票定多空，每天 UTC 收盘换一次方向，始终在场；单币年化波动目标 60% 缩仓，4×ATR 灾难止损。",
     "params": {"lookbacks": [42, 180, 360], "atr_stop_mult": 4.0, "name_vol_target": 0.6}, "signal": sig_tsmom,
     "overrides": {"atr_stop_mult": 4.0, "name_vol_target": 0.6, "name_vol_lookback": 180}},
    {"id": "xsmom", "no": 4, "name": "横截面动量轮动", "interval": "4h", "kind": "轮动",
     "desc": "每 7 天按过去 30 天收益给 8 个币排名：做多前 2 名（现货）、做空后 2 名（永续），其余空仓；单币波动目标 60%，4×ATR 灾难止损。",
     "params": {"lookback": 180, "top": 2, "rebalance_days": 7, "atr_stop_mult": 4.0, "name_vol_target": 0.6}, "signal": sig_xsmom,
     "overrides": {"atr_stop_mult": 4.0, "name_vol_target": 0.6, "name_vol_lookback": 180}},
    {"id": "meanrev_1h", "no": 5, "name": "短线均值回归（1h 布林+RSI）", "interval": "1h", "kind": "均值回归",
     "desc": "1 小时 K 线：收盘跌破布林下轨(20,2)且 RSI14<30 做多、升破上轨且 RSI>70 做空，回到中轨或持有 24 根离场；2×ATR 止损。",
     "params": {"bb_n": 20, "bb_k": 2.0, "rsi_n": 14, "rsi_lo": 30, "rsi_hi": 70, "max_hold": 24, "atr_stop_mult": 2.0},
     "signal": sig_meanrev, "overrides": {"atr_stop_mult": 2.0, "interval": "1h", "slow_ma": 150}},
    {"id": "daily_4h", "no": 6, "name": "日线定向 + 4h 回调入场", "interval": "4h", "kind": "多周期",
     "desc": "日线 SMA10>SMA50 只做多、反之只做空；4h RSI14 从 40 下方回升（空头从 60 上方回落）时入场，日线方向改变离场；2×ATR 止损。日线 10/50 只用 2026-03-05 前数据在 4 组里选出（事先为 20/50）。",
     "params": {"fast_d": 10, "slow_d": 50, "rsi_n": 14, "rsi_lo": 40, "rsi_hi": 60, "atr_stop_mult": 2.0},
     "signal": sig_daily_4h, "overrides": {"atr_stop_mult": 2.0}},
    {"id": "funding_carry", "no": 7, "name": "资金费率套利（期现对冲）", "interval": "8h", "kind": "套利",
     "desc": "同币现货多 + 永续空等额对冲（方向中性），最近 9 次（3 天）平均资金费率 > 0.01%/8h 时持有、< 0 时撤出，赚资金费。用 Gate 官方资金费率历史（OKX 公共接口只给约 3 个月）。",
     "params": {"window": 9, "enter_rate": 0.0001, "exit_rate": 0.0}, "signal": None, "overrides": {}, "separate_sim": True},
    {"id": "ma_trend_lsp", "no": 8, "name": "双均线 + 多空平价 + 风险预算（候选）", "interval": "4h", "kind": "趋势·仓位构建",
     "desc": "信号、止损、过滤与 #1 完全相同；只改仓位：较小一侧信号书的单币风险 / 权重上限放大到与较大一侧相同（最多 3 倍，ls_parity_cap 3），"
             "单笔风险 3%、组合波动目标 50%。多空永续 10× 下 walk-forward 12 格全胜 #1，180 天滚动窗口约八成更好、回撤九成不更差；"
             "2026-03-05 后 5/8 个月更好，尚未改默认（docs/STRATEGY_FORMULAS.md「C3+RB30」）。",
     "params": {"ls_parity_cap": 3.0, "max_risk_per_trade": 0.03, "port_vol_target": 0.5}, "signal": None,
     "overrides": {"ls_parity_cap": 3.0, "port_vol_target": 0.5}, "risk_overrides": {"max_risk_per_trade": 0.03}},
    {"id": "ma_trend_lsp_hp", "no": 9, "name": "#8 + 多空对冲对乘数（候选）", "interval": "4h", "kind": "趋势·仓位构建",
     "desc": "在 #8 之上再改仓位：某币持仓方向与另一币相反、且两币最近 180 根永续收益相关 ≥ 0.5 时（多空对冲对），"
             "该币单币风险 / 权重乘数 × 1.5（hedge_pair_w 180 / c 0.5 / h 1.5）；信号、止损、过滤与 #1 相同，总敞口上限不变。"
             "4 个 4h 相位收益与 2026-03 后都优于 #8，尚未改默认（docs/STRATEGY_FORMULAS.md「对冲对乘数」）。",
     "params": {"ls_parity_cap": 3.0, "max_risk_per_trade": 0.03, "port_vol_target": 0.5, "hedge_pair_w": 180, "hedge_pair_c": 0.5,
                "hedge_pair_h": 1.5}, "signal": None,
     "overrides": {"ls_parity_cap": 3.0, "port_vol_target": 0.5, "hedge_pair_w": 180, "hedge_pair_c": 0.5, "hedge_pair_h": 1.5},
     "risk_overrides": {"max_risk_per_trade": 0.03}},
    {"id": "ma_trend_crowd_es", "no": 10, "name": "双均线 + 同侧拥挤上限 + 尾部厚度乘子（候选）", "interval": "4h", "kind": "趋势·仓位构建",
     "desc": "信号、止损、过滤与 #1 完全相同；只改仓位：某侧有 n 个币持信号时该侧单币风险 / 权重乘数 × 1.25·min(1, 5/n)（side_crowd_cap 5 / mult 1.25），"
             "再乘 ES 尾部厚度乘子（最近 120 根 ES/σ 相对正态越厚越小，name_es_w 120 / k 2，在有信号的币间归一）。总敞口上限不变。"
             "深历史未见段、未调参 8 币、随机 8 币 20 组 Sharpe 全部更高，尚未改默认（docs/STRATEGY_FORMULAS.md「CROWD × ES 叠加」）。",
     "params": {"side_crowd_cap": 5.0, "side_crowd_mult": 1.25, "name_es_w": 120, "name_es_k": 2.0}, "signal": None,
     "overrides": {"side_crowd_cap": 5.0, "side_crowd_mult": 1.25, "name_es_w": 120, "name_es_k": 2.0}},
    {"id": "ma_trend_regime_vote", "no": 11, "name": "双均线 + BTC 体制线多周期投票（候选）", "interval": "4h", "kind": "趋势·体制过滤",
     "desc": "信号、止损、仓位与 #1 完全相同；只改 BTC 体制过滤：BTC 现货收盘低于 SMA600 / 900 / 1200 / 1500 / 1800 中至少 3 条才不开多"
             "（btc_regime_vote_k 3），代替单一 SMA1200，降低体制线周期的选参运气。深历史未见段 Sharpe 三组都更高、2026-03 后与 #1 相同，"
             "但差异只来自少数几次体制切换，尚未改默认（docs/STRATEGY_FORMULAS.md「多周期投票」）。",
     "params": {"btc_regime_ma": 1200, "btc_regime_vote_k": 3}, "signal": None, "overrides": {"btc_regime_vote_k": 3}},
    {"id": "ma_trend_regime_eth", "no": 12, "name": "双均线 + ETH 体制线（候选）", "interval": "4h", "kind": "趋势·体制过滤",
     "desc": "信号、止损、仓位与 #1 完全相同；只把体制过滤的来源从 BTC 换成 ETH：同所官方 ETH 现货收盘 < SMA1200 时不新开多"
             "（btc_regime_symbol ETHUSDT），空单与已有仓不受影响。双重留出 5 组深历史 Sharpe 全部更高、2026-03 后收益 5/5 更高，"
             "但调参窗口 2026-03 前少 23–37 点，尚未改默认（docs/STRATEGY_FORMULAS.md「体制过滤的数据来源替换」）。",
     "params": {"btc_regime_ma": 1200, "btc_regime_symbol": "ETHUSDT"}, "signal": None, "overrides": {"btc_regime_symbol": "ETHUSDT"}},
    {"id": "capitulation_1h", "no": 13, "name": "全市场急跌投降反弹（短线 1h，候选）", "interval": "1h", "kind": "短线·事件",
     "desc": "1 小时 K 线：交易池等权篮子 24 小时对数收益 ≤ −10% 且至少 7/8 个币下跌时，下一根开盘等权做多全部币，持有 24 小时离场；"
             "持仓期内不重复触发。单币名义上限 6.25% 权益（8 币合计约 0.5×），不设紧止损（50×ATR 灾难线）。"
             "OKX 官方 1h 永续 2022 年起 47 次事件，压力费均值 +177 bps/笔，未调参 8 币同样为正；叠加默认后深历史 Sharpe 0.62 → 0.92（docs/STRATEGY_FORMULAS.md「投降反弹」）。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 24, "breadth": 0.875}, "signal": sig_capitulation,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    {"id": "capitulation_dvol_1h", "no": 14, "name": "投降 ∪ ETH 隐含波动冲击反弹（短线 1h，候选）", "interval": "1h", "kind": "短线·事件",
     "desc": "1 小时 K 线：#13 投降事件（篮子 24h 对数收益 ≤ −10% 且至少 7/8 下跌）或 Deribit 官方 ETH DVOL 已收盘小时线 168h z 分数 ≥ 3，"
             "任一成立 → 下一根开盘等权做多全部币，持有 48 小时离场，持仓期内不重复触发。单币名义上限 6.25% 权益（8 币合计约 0.5×），"
             "50×ATR 灾难线。OKX 官方 1h 永续子账本 train / test / 2026-03 后 +191% / +83% / +22.8%（#13 规则 +29% / +59% / +3.5%），"
             "叠加 #1 后三段 Sharpe 0.72 / 1.48 / 2.28 → 1.47 / 2.15 / 2.66（docs/STRATEGY_FORMULAS.md「投降 ∪ DVOL」两节）。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 48, "breadth": 0.875, "dvol_currency": "ETH", "dvol_window": 168, "dvol_z": 3.0},
     "signal": sig_capitulation_dvol,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    {"id": "cny_fix_basket_1h", "no": 16, "name": "人民币中间价篮子走弱冲击做多（短线 1h，弱观察）", "interval": "1h", "kind": "短线·事件",
     "desc": "1 小时 K 线：官方人民币汇率中间价（09:15 北京 = 01:15 UTC）美元 / 欧元 / 日元三币日变动均值对前 120 个公布日稳健 z ≥ 2"
             "（人民币对中间价篮子异常走弱）→ 当天 02:00 UTC 开盘等权做多全部币，持有 24 小时离场，持仓期内不重复触发。"
             "单币名义上限 6.25% 权益（8 币合计约 0.5×），50×ATR 灾难线。OKX 官方 1h 永续 train / test / 2026-03 后 +57 / +78 / +157 bps/笔"
             "（38 / 15 / 10 次，真实费 + 资金费），未调参 new8 +72 / +53 / +116，Gate 2026-03 后 +158；t 均 < 2、post 逐月 3/7，弱观察，只做纸面前向检验"
             "（docs/pboc_cny_fixing_shock_event_1h.md）。",
     "params": {"fix_window": 120, "fix_z": 2.0, "hold": 24}, "signal": sig_cny_fix_basket,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    {"id": "thick_hour_shock_fade_1h", "no": 24, "name": "热时段季节性冲击反转（短线 1h，弱观察）", "interval": "1h", "kind": "短线·事件",
     "desc": "1 小时 K 线逐币：单根收益相对该币「同一周内小时」前 12 周平均绝对收益 ≥ 6 倍，且该时段是结构性热时段（同时段成交量中位数 ≥ 1/0.6 ≈ 1.67 倍全时段中位数，"
             "实际集中在 13–16 UTC 美股开盘 / 美国数据时段）→ 下一根开盘反向开仓，持有 24 小时离场；同币持仓期内不重复触发。单币名义上限 12.5% 权益，50×ATR 灾难线。"
             "OKX 官方 1h 永续 d8 train / test / 2026-03 后 +158 / +92 / +139 bps/笔（135 / 51 / 50 笔），未调参 new8 +166 / +246 / +150，Gate 2026-03 后 +174；"
             "但非预注册先验（先验「冷时段反转」4/8 失败）、按触发小时聚类 t < 2、test 段 97% 盈利来自同一小时、post 逐月 4/6，只做纸面前向检验"
             "（docs/thick_hour_shock_fade_event_1h.md）。",
     "params": {"weeks": 12, "min_weeks": 8, "tau": 0.6, "k": 6.0, "hold": 24, "vol_window": 2016, "vol_min": 1500},
     "signal": sig_thick_hour_shock_fade, "bars": 2300,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.125, "max_risk_per_trade": 0.05}},
    # #22 / #23：#13 / #14 同信号 + P&L 自适应仓位乘子（qtw/pnl_adapt.py；仅影子子账本，实盘强制关；研究否决，只做纸面前向对照）
    {"id": "capitulation_1h_pnl", "no": 22, "name": "#13 + 自身 P&L 自适应仓位（短线 1h，对照）", "interval": "1h", "kind": "短线·事件",
     "desc": "信号 / 持有 / 止损与 #13 完全相同；入场前按本子账本已平仓事件的未缩放篮子收益算乘子 mult = clip(1 + k(E_N − mu)/s, 0.25, 1.5)"
             "（N = 3, k = 0.5, s = 200 bps，顺势；不足 N + 3 笔乘子 1），整篮同乘。研究否决（docs/pnl_adapter_capitulation_1h.md），只作 #13 的纸面对照。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 24, "breadth": 0.875}, "signal": sig_capitulation,
     "pnl_adapt": {"N": 3, "k": 0.5, "s": 0.02, "lo": 0.25, "hi": 1.5, "sgn": 1},
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    {"id": "capitulation_dvol_1h_pnl", "no": 23, "name": "#14 + 自身 P&L 自适应仓位（短线 1h，对照）", "interval": "1h", "kind": "短线·事件",
     "desc": "信号 / 持有 / 止损与 #14 完全相同；仓位乘子同 #22。研究否决（docs/pnl_adapter_capitulation_1h.md），只作 #14 的纸面对照。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 48, "breadth": 0.875, "dvol_currency": "ETH", "dvol_window": 168, "dvol_z": 3.0},
     "signal": sig_capitulation_dvol,
     "pnl_adapt": {"N": 3, "k": 0.5, "s": 0.02, "lo": 0.25, "hi": 1.5, "sgn": 1},
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    # #30 / #31：#14 / #13 同信号 + 到期时篮子浮盈 > 0 再持有 12 根（qtw/shadow.py::_maybe_win_extend；仅影子子账本，弱观察，纸面前向检验）
    {"id": "capitulation_dvol_1h_wext", "no": 30, "name": "#14 + 到期浮盈延长 12h（短线 1h，弱观察）", "interval": "1h", "kind": "短线·事件",
     "desc": "信号 / 入场 / 仓位 / 止损与 #14 完全相同；准时到期（入场 + 48 根）那根按已收盘价算整篮浮盈，> 0 则全篮再持有 12 根（只延长一次），"
             "≤ 0 照常平仓；停机晚到不延长。研究非先验（先验「亏损延长」否决），OKX d8 train / test / post +221 / +201 / +327 vs 基线 +217 / +185 / +191 bps/笔，"
             "new8 与 Gate 同向，但深历史增益仅 +3 bps、post 增益集中在 2026-08（docs/capitulation_conditional_hold_extension_1h.md）。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 48, "breadth": 0.875, "dvol_currency": "ETH", "dvol_window": 168, "dvol_z": 3.0},
     "signal": sig_capitulation_dvol, "win_ext": 12,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
    {"id": "capitulation_1h_wext", "no": 31, "name": "#13 + 到期浮盈延长 12h（短线 1h，弱观察）", "interval": "1h", "kind": "短线·事件",
     "desc": "信号 / 入场 / 仓位 / 止损与 #13 完全相同；准时到期（入场 + 24 根）那根整篮浮盈 > 0 则再持有 12 根（只延长一次），否则照常平仓；停机晚到不延长。"
             "研究非先验：OKX d8 train / test / post +220 / +256 / +418 vs +194 / +211 / +255 bps/笔（28 / 18 / 3 笔），随机延长安慰剂分位 0.58 / 0.88 / 0.52"
             "（docs/capitulation_conditional_hold_extension_1h.md）。",
     "params": {"lookback": 24, "drop": 0.10, "hold": 24, "breadth": 0.875}, "signal": sig_capitulation, "win_ext": 12,
     "overrides": {"interval": "1h", "atr_stop_mult": 50.0, "name_vol_target": 0.0, "slow_ma": 150},
     "risk_overrides": {"max_weight_per_name": 0.0625, "max_risk_per_trade": 0.05}},
]
BY_ID = {s["id"]: s for s in STRATEGIES}

# 研究结论（output/research_multi_strategy_*.csv，2026-11-13 PT），按事先声明规则得出；页面与影子子账本读取这里
RESEARCH_PATH = __import__("pathlib").Path(__file__).with_name("multi_strategy_research.json")


def load_research() -> dict:
    try:
        import json
        return json.loads(RESEARCH_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


VERDICTS: dict[str, dict] = load_research().get("verdicts", {})
# 仓位构建变体的结论来自单独研究（多空永续 10× 口径，与上面 JSON 的多策略对比口径不同），不写进 JSON
VERDICTS.setdefault("ma_trend_lsp", {"status": "观察", "reason": (
    "2026-11-13 研究（多空永续 10× + 官方资金费）：整段 Gate +214.9% / OKX +218.8%（#1 同口径 +163.3% / +165.4%），夏普 2.02 / 2.05，"
    "回撤 −15.1% / −15.2%，2026-03-05 后 +73.4% / +72.5%；按训练期 Sharpe 二选一的 walk-forward 12 格全胜 #1；2026-03 后逐月 5/8 更好，"
    "未达改默认余量。信号与 #1 相同，只改仓位，不进影子子账本。CSV：output/research_c3_rb30_walkforward_rolling_perp_both_10x.csv。"
    "注意（2026-11-13 币池外留出）：换到从未调参的 8 个币上 #8 不如 #1（Gate −0.6% vs +24.1%，OKX −5.5% vs +13.6%），"
    "16 选 8 随机子集里对 #1 基本是抛硬币，增量视为默认 8 币特有。CSV：output/research_hedge_pair_out_of_universe.csv")})

VERDICTS.setdefault("ma_trend_lsp_hp", {"status": "观察", "reason": (
    "2026-11-13 研究（多空永续 10× + 官方资金费）：叠加在 ls_parity_cap 3 上整段 Gate +296.1% / OKX +323.4%（仅 C3 +230.6% / +237.7%），"
    "Sharpe 2.21 / 2.28，回撤约 −15%，12/12 安慰剂胜出，3 / 6 / 12 个月 walk-forward 真实费率全赢；4h 相位检验叠加 C3+RB30 后 4/4 相位收益与 "
    "2026-03 后都更高、Sharpe 不输。2026-03 后逐月 5/8 更好，未达改默认门槛。CSV：output/research_hedged_pair_phase_offset_perp_both_10x.csv。"
    "降为弱观察（2026-11-13 币池外留出）：未调参的 8 个币上 #9 Gate −13.9% / OKX −18.6%（#1 +24.1% / +13.6%），回撤 −34% ~ −38%；"
    "16 选 8 随机子集 40 组对 #8 收益约六七成更高但 Sharpe 只有约一半更高、回撤深约 2.5 点，主要是放大敞口。"
    "CSV：output/research_hedge_pair_out_of_universe.csv")})

VERDICTS.setdefault("ma_trend_regime_vote", {"status": "观察", "reason": ("强观察。"
    "2026-11-14 研究（多空永续 10× + 官方资金费，scratch/drgv）：深历史未见段日 Sharpe OKX 8 币 0.81 / Gate 8 币 0.31 / OKX 7 币 0.80"
    "（#1 0.71 / 0.09 / 0.77），回撤 −24.6% / −29.9% / −26.6%（#1 −28.7% / −36.5% / −26.9%），压力费同向；调参窗口与 2026-03 后与 #1 逐位相同。"
    "逐月差异只出现在少数体制切换月份（未见段更好 / 更差 2/2、5/6、6/3），未达改默认门槛。不进影子子账本。"
    "CSV：output/research_deep_history_btc_regime_vote.csv。")})
VERDICTS.setdefault("ma_trend_regime_eth", {"status": "观察", "reason": ("强观察。"
    "2026-11-14 研究（多空永续 10× + 官方资金费，scratch/drsrc）：双重留出 5 组（OKX8 / OKX7 / Gate8 深历史、OKX / Gate 未调参 new8）"
    "未见段日 Sharpe 1.09 / 1.00 / 0.38 / 0.40 / −0.01（#1 0.71 / 0.77 / 0.09 / 0.24 / −0.32），2026-03 后收益 5/5 高 1–4 点，"
    "N 1050 / 1350 邻域平滑，ETH 时移安慰剂在默认币池更差；但调参窗口 2026-03 前少 23–37 点，未达改默认门槛，按月复查。不进影子子账本。"
    "CSV：output/research_regime_source_swap_deep.csv、output/research_regime_source_swap_eth_combo.csv。")})
VERDICTS.setdefault("ma_trend_crowd_es", {"status": "观察", "reason": ("强观察。"
    "2026-11-14 研究（多空永续 10× + 官方资金费，scratch/stack）：深历史未见段日 Sharpe OKX 8 币 0.91 / Gate 8 币 0.51 / OKX 7 币 1.10（#1 0.71 / 0.09 / 0.77），"
    "回撤 −26% / −26% / −25%（#1 −29% / −37% / −27%）；调参窗 Sharpe 2.0 左右（#1 1.74）；2026-03 后收益三组都更高（+66.5% / +64.4% / +67.1% 对 +61.5% / +62.0% / +52.1%），"
    "压力费同向。未调参 8 币 Gate 0.80 / OKX 0.63（#1 0.58 / 0.42），随机 8 币 20 组 Sharpe 与收益 Gate 20/20、OKX 20/20 更高。"
    "邻域 C4–6 × m1.0–1.5 × ES W90–150 k1.5–2.5 全部优于 #1。未改默认：默认 8 币 2026-03 后逐月只 3–4/9 个月更好（门槛 6/9）。"
    "信号与 #1 相同，只改仓位，不进影子子账本。CSV：output/research_sizing_stack_crowd_es_pv.csv、output/research_sizing_stack_crowd_es_neighborhood.csv")})


VERDICTS.setdefault("capitulation_1h", {"status": "观察", "reason": ("强观察（短线）。"
    "2026-11-14 研究（scratch/capit）：OKX 官方 1h 永续 2022-01 起，事件 = 8 币篮子 24h 对数收益 ≤ −10% 且 ≥ 7/8 下跌，等权做多 24h，"
    "压力费 15.1 bps×2 + 资金费：训练 +173 / 测试 +191 bps/笔（28 / 18 次），每年为正；未调参 new8 训练 +240 / 测试 +126；"
    "止损全部变差；叠加默认 0.5× 后深历史 Sharpe 0.62 → 0.92、调参窗 1.48 → 1.85、回撤略浅；2026-03 后只有 1 次事件，无法逐月检验。"
    "进影子子账本做真实纸面前向检验。CSV：output/research_basket_capitulation_validation.csv、output/research_basket_capitulation_combo_default.csv。")})

VERDICTS.setdefault("capitulation_dvol_1h", {"status": "观察", "reason": ("强观察（短线，#13 升级候选）。"
    "2026-11-14 研究（scratch/dvcap、scratch/dvstack）：OKX 官方 1h 永续 d8 子账本 train / test / post +191% / +83% / +22.8%，日 Sharpe 1.26 / 1.47 / 1.82；"
    "未调参 new8 +185% / +76% / +43%；Gate 2025-09 起 +35%；触发平移 720h 安慰剂 +11% / −21% / −3%；2022–2026 每年为正；"
    "post 逐月 4 好 / 3 小亏 / 2 空仓。叠加 #1（w 0.5）三段 Sharpe 0.72 / 1.48 / 2.28 → 1.47 / 2.15 / 2.66，压力费同向。"
    "进影子子账本做真实纸面前向检验（DVOL 实时取 Deribit 公共接口）。"
    "CSV：output/research_dvol_capitulation_combined_subbook_1h.csv、output/research_dvol_cap_overlay_on_4h_book.csv。")})


VERDICTS.setdefault("cny_fix_basket_1h", {"status": "观察", "reason": ("弱观察（短线，纸面前向检验）。"
    "2026-11-22 研究（scratch/pbocfix1h）：官方人民币中间价（国家外汇管理局官方查询页 / 历史工作簿，来源外汇交易中心）2019-01 → 2026-11 共 1,913 个公布日；"
    "324 格事先登记。事先首选 美元单币 L120 k2 走弱→做多 H24 深历史 −30 bps/笔、post 仅 3 次 → 否决；事先备选 三币篮子 L120 k2 走弱→做多 H24 "
    "8/8 为正：OKX train / test / post +57 / +78 / +157 bps/笔（38 / 15 / 10 次），new8 +72 / +53 / +116，Gate post +158；L×k 九格全部 8/8；"
    "全网格 8/8 可用格 22 个 vs 平移 ±5/±20/±60 日安慰剂 2–11 个；随机日安慰剂分位 train 0.82 / test 0.89 / post 1.00。"
    "但 t 值都 < 2（0.8 / 0.7 / 1.7）、2022 年 −86 bps、post 逐月 3/7 正且靠 8/20、9/3 两笔，故只进影子子账本做真实纸面前向检验，不改默认。"
    "CSV：output/research_pboc_cny_fixing_shock_event_1h.csv、output/research_pboc_cny_fixing_shock_event_1h_supp.csv。")})


VERDICTS.setdefault("thick_hour_shock_fade_1h", {"status": "观察", "reason": ("弱观察（短线，纸面前向检验）。"
    "2026-11-28 研究（scratch/thinhour1h，预注册 32 格 sha b7468ecd…）：先验「冷时段冲击反转」thin_tau0.75_k4_fade_H12 4/8 失败、回退 thin_tau0.6_k6_fade_H24 6/8（test −29 bps）；"
    "非先验 thick_tau0.6_k6_fade_H24 8/8：OKX d8 train / test / post +158 / +92 / +139 bps/笔，new8 +166 / +246 / +150，Gate post +174、窗口 +152，压力费 post +119 / +154；"
    "k 4–7、tau 0.55–0.65、H 6–48 逐笔均值全为正；同时段随机安慰剂分位 97–100。但按触发小时聚类 t：OKX 1.69 / 0.63 / 1.69、Gate 2.30 / 2.18，"
    "test 段 97% 盈利来自一个小时，post 逐月 4/6（门槛 6/9），不改默认，只进影子子账本。CSV：output/research_thick_hour_shock_fade_event_1h.csv。")})

_PNL_V = ("弱观察（短线，纸面对照，P&L 自适应仓位已被研究否决）。2026-11-28 研究（scratch/pnladapt）：OKX / Gate 官方 1h 永续，真实 + 压力费，"
          "预注册 18 格 N×k×顺逆；顺势在 deep / test 段全部差于未缩放基线，post 事件太少无法检验，打乱乘子安慰剂分位 < 0.5。"
          "只进影子子账本做真实纸面对照（live 强制关）。CSV：output/research_pnl_adapter_capitulation_1h.csv。")
VERDICTS.setdefault("capitulation_1h_pnl", {"status": "观察", "reason": _PNL_V})
VERDICTS.setdefault("capitulation_dvol_1h_pnl", {"status": "观察", "reason": _PNL_V})
_WEXT_V = ("弱观察（短线，纸面前向检验）。2026-11-30 研究（scratch/capext1h，预注册 18 格 sha 0a3fcf01…）：先验「到期亏损再持有 24h」"
           "B14_Lfix_E24 0/8 否决、回退 B13_Lfix_E24 随机延长安慰剂分位 0.72 否决；非先验「到期浮盈 > 0 再持有 12h」Wfix_E12 在 #13 / #14 两本、"
           "OKX d8 / new8 / Gate 8/8 切片均值不差于基线，#14 合并段随机延长安慰剂分位 OKX 0.94 / new8 1.00 / Gate 0.96，E6–E15 邻域 test / post 同向；"
           "但深历史（< 2024-10-21）增益只有 +3 bps（安慰剂分位 0.82）、post 逐月 4 好 / 2 平 / 2 差且增益集中在 2026-08，不改 #13 / #14，只进影子子账本。"
           "CSV：output/research_capitulation_conditional_hold_extension_1h.csv、output/research_capitulation_conditional_hold_extension_1h_posthoc.csv。")
VERDICTS.setdefault("capitulation_dvol_1h_wext", {"status": "观察", "reason": _WEXT_V})
VERDICTS.setdefault("capitulation_1h_wext", {"status": "观察", "reason": _WEXT_V})


def strategy_cfg(cfg: dict, sid: str) -> dict:
    """在默认 cfg 上套该策略的执行层覆盖。#1 原样返回（深拷贝）；沿用 #1 信号的变体只覆盖仓位参数。"""
    c = copy.deepcopy(cfg)
    spec = BY_ID[sid]
    if spec["signal"] is None:
        # 沿用 #1 信号的仓位构建变体（如 ma_trend_lsp）：不套 _NEUTRAL，只覆盖仓位参数
        c["strategy"].update(spec.get("overrides") or {})
        c["risk"].update(spec.get("risk_overrides") or {})
        return c
    c["strategy"].update(_NEUTRAL)
    c["strategy"].update(spec["overrides"])
    c["risk"].update(spec.get("risk_overrides") or {})
    return c


def signal_fn(sid: str):
    spec = BY_ID[sid]
    if spec["signal"] is None:
        return None
    return lambda ind, idx, syms: spec["signal"](ind, idx, syms, spec["params"])


def run(sid: str, data: dict, cfg: dict, btc_spot=None) -> dict:
    """跑一套策略的组合回测（同一执行引擎）。资金费率套利走独立模拟（qtw.carry），这里不支持。"""
    spec = BY_ID[sid]
    if spec.get("separate_sim"):
        raise ValueError("资金费率套利使用独立的期现对冲模拟")
    c = strategy_cfg(cfg, sid)
    res = B.run_backtest(data, c, signals=signal_fn(sid), btc_spot=btc_spot)
    if spec["signal"] is not None:
        res["summary"]["rule_id"] = sid
        res["summary"]["signal_rule"] = spec["desc"]
    res["summary"]["strategy_id"] = sid
    return res


def latest_signals(sid: str, data: dict, cfg: dict, detail: bool = False, arrays: bool = False):
    """最新一根已收盘 K 线上的目标方向 {sym: -1/0/1}（影子子账本在收盘事件里调用）。
    detail=True 时返回 (方向, 信号已持续根数 {sym: int|None}, 对齐后的 K 线开盘时间索引)；
    再加 arrays=True 时多返回完整信号序列 {sym: array}（停机缺口补扫触发用）。"""
    spec = BY_ID[sid]
    fn = signal_fn(sid)
    if fn is None or spec.get("separate_sim"):
        return (({}, {}, None, {}) if arrays else ({}, {}, None)) if detail else {}
    syms = sorted(s for s in data.get("spot", {}) if s in data.get("perp", {}))
    ind = {m: {s: data[m][s].set_index("open_time", drop=False) for s in syms} for m in ("spot", "perp")}
    idx = None
    for m in ind.values():
        for d in m.values():
            idx = d.index if idx is None else idx.intersection(d.index)
    idx = idx.sort_values()
    al = {m: {s: ind[m][s].loc[idx] for s in syms} for m in ind}
    sig = fn(al, idx, syms)
    last = {s: int(v[-1]) for s, v in sig.items()}
    if not detail:
        return last
    if arrays:
        return last, _signal_ages(sig, spec), idx, sig
    return last, _signal_ages(sig, spec), idx


def is_event(sid: str) -> bool:
    """事件型短线策略（#13 / #14 等）：信号 = 触发后固定持有 H 根，迟到的入场不等于回测里的入场。"""
    return "事件" in str(BY_ID[sid].get("kind", ""))


def _signal_ages(sig: dict, spec: dict) -> dict:
    """每个币当前非零信号已经持续了几根（0 = 最新一根已收盘 K 线就是触发 / 翻转那根）。
    事件型策略的持有段长度固定为 hold，连续两段首尾相接时按 hold 取模，得到距本次触发的根数。"""
    H = int((spec.get("params") or {}).get("hold") or 0) if "事件" in str(spec.get("kind", "")) else 0
    out = {}
    for s, v in sig.items():
        v = np.asarray(v)
        if not len(v) or int(v[-1]) == 0:
            out[s] = None
            continue
        r = 1
        while r < len(v) and int(v[-1 - r]) == int(v[-1]):
            r += 1
        out[s] = (r - 1) % H if H > 0 else r - 1
    return out


def public_list() -> list[dict]:
    out = []
    for s in STRATEGIES:
        v = VERDICTS.get(s["id"], {})
        out.append({k: s[k] for k in ("id", "no", "name", "interval", "kind", "desc", "params")} | {"verdict": v})
    return out
