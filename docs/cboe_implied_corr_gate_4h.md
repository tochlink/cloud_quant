# 长线新族：Cboe 官方隐含相关性指数（COR1M / COR3M）与离散指数（DSPX）→ 4h 默认书入场闸门（2026-11-29 ~20:30–20:50 PST，研究，不改默认；否决）

## 查重
- 本轮原计划「OKX 月度储备证明」已测（`docs/okx_por_liability_gate_4h.md`），换题。
- rg（中英同搜）`implied correlation / 隐含相关 / COR1M / COR3M / COR9D / DSPX / dispersion index / 离散指数` 于 `docs/STRATEGY_FORMULAS.md`、301 个 `docs/*.md`、1,611 个 `output/research_*.csv`（名与内容）、scratch、`ROTATION_LOCK.txt`：**0 条**。已测的 Cboe 族（跨资产隐含波动 OVX/GVZ/VXN/RVX、SKEW、VIX 期限结构、认沽认购比、期权成交活跃度）与相关性族（股债相关、BTC–纳指 / 黄金相关、加密两两相关 / 截面离散）的勿重测都不覆盖「美股成分股期权隐含平均相关 / 隐含离散」。本轮记忆检索工具不可用，查重靠本地文件与任务开头注入的记忆。详见 `scratch/cboeimpcorr4h/DEDUPE.md`。

## 机制与公式（看 PnL 前锁定）
- COR1M / COR3M = S&P 500 前 50 成分股期权隐含的平均相关（1 个月 / 3 个月）；DSPX = 成分股预期离散度。隐含相关上升 = 宏观同涨同跌 / 恐慌定价 → 对加密新开仓不利；回落 = 平静 / 个股主导 → 有利。
- `a = MA_s(log X) − MA_L(log X)`（只在官方交易日上滚动）；flag = 1（有利）当 a < −k，k = 0。
- 序列 X：`cor3m`、`cor1m`、`dspx`；形式 (s, L) ∈ {(20,120), (20,250), (60,250)}；侧：long_off（不利时不开新多）/ cap_short_off（有利时不开新空）/ both / contra_both（反向）。只拦默认书 #1（双均线 50/150，8 币永续双向）的新开仓，持仓 / 止损 / 出场不变。
- 3 × 3 × 4 = **36 格**；`scratch/cboeimpcorr4h/PRE_REGISTER.json` 2026-11-29 20:32 PST 锁定，sha256 `550df8ea2a9dc152…7a1ec3`。先验 `cor3m_s20_L250_long_off`；回退 `cor1m_s20_L250_long_off`。

## 数据（只用官方，不编造、不回补、不插值）
- 信号：Cboe 官方指数历史 `cdn.cboe.com/api/global/us_indices/daily_prices/{COR1M,COR3M,DSPX}_History.csv` 日收盘，取 2014-06-19 → 2026-11-27（COR1M 3,130 / COR3M 3,125 / DSPX 3,129 个交易日），存 `output/cboe_implied_corr_official_daily.csv`。缺口：对照 VIX（含 GTH 节假日）日历只缺美股休市日；COR3M 另缺 5 个 2021 年前的孤立日、DSPX 缺 1 天，均不填补。D 日 **D+1 12:00 UTC** 才用，前向填充到 4h。
- 交易：官方 OKX d8（2023-02→）/ Gate d8（2022-07→）/ OKX d7_noBNB（2022-04→）4h 永续 + 现货信号（`scratch/cnmargin4h/deep`，至 2026-11-29），官方资金费；默认参数 = 生产回测；同脚本基线。分段 deep_unseen < 2024-10-21、tune 2024-10-21 → 2026-03-05、post 2026-03-05 → 2026-11-28。真实费：永续 maker 2 / taker 5.1 bps；压力：现货 taker 20 / 永续 taker 15.1 bps（只在 new8 上跑；主表无格达到观察门槛，按预注册跳过）。
- 占用率（flag=1 比例，deep / tune / post）：cor3m s20L250 0.75 / 0.67 / 0.75；cor1m s20L250 0.69 / 0.59 / 0.76；dspx s60L250 0.59 / 0.25 / 0.16。

## 结果（`output/research_cboe_implied_corr_gate_4h.csv` 168 行；`_new8.csv` 16 行）
收益 % / 日 Sharpe：

| 格 | OKX d8 deep | OKX d8 tune | OKX d8 post | Gate d8 deep | Gate d8 post | d7 post | 9 切片 | post 月胜/负（OKX/Gate） |
|---|---|---|---|---|---|---|---|---|
| 基线 | +35.14 / 0.71 | +85.08 / 1.47 | +72.37 / 2.47 | −4.32 / 0.08 | +72.80 / 2.49 | +60.37 / 2.32 | — | — |
| 先验 cor3m_s20_L250_long_off | +37.51 / 0.75 | +29.72 / 0.75 | = 基线 | +14.47 / 0.34 | = 基线 | = 基线 | 3/9 | 0/0、0/0 |
| 回退 cor1m_s20_L250_long_off | +40.35 / 0.80 | +17.38 / 0.52 | = 基线 | +16.41 / 0.37 | = 基线 | = 基线 | 3/9 | 0/0、0/0 |
| 最佳 dspx_s60_L250_cap_short_off（非先验） | +25.35 / 0.62 | +122.17 / 1.78 | +72.37 / 2.47 | −5.08 / 0.04 | +72.79 / 2.49 | = 基线 | 6/9 | 0/1、0/1 |
| cor1m_s20_L120_contra_both（反向） | +51.65 / 1.01 | +99.09 / 1.86 | +50.19 / 2.11 | +30.04 / 0.56 | +50.50 / 2.12 | +51.92 / 2.21 | 6/9 | 2/4、2/4 |

- 先验 / 回退：tune 段（2024-10 → 2026-03）Sharpe 从 1.47 跌到 0.5–0.75（拦掉的新多恰好是该段盈利的趋势单）；post 不拦任何新多（= 基线）。
- 唯一 6/9 是非先验 DSPX 格：只在 tune 段改善，deep 在 OKX / Gate 都输，post 实际持平略差（月 0/1）。
- 邻域（围绕 dspx_s60_L250_cap_short_off）：s10 3/9（post −42.8 pp）、s40 1/9、L180 4/9（post −43.3 pp）、L500 3/9、k−0.05 2/9（post −40.2 pp）、k+0.05 3/9——崩塌。
- 安慰剂（3 套胜数合计）：平移 −60d **6/9 且 post 更好**（OKX +76.53 / Gate +77.36，月 3/2、4/1）、−365d 5、+365d 4、±30d 4、+180d 3、−120d 3、+60d 0；30 天块洗牌 0 / 4 / 3 / 2 / 0——真实格不优于安慰剂。
- new8 未调参（OKX / Gate，2024-12 → ，pre / post 收益 %·Sharpe）：基线 OKX +17.74/0.57、+9.54/0.65，Gate +15.64/0.53、+23.39/1.27。先验 pre 崩（OKX −5.37/0.07、Gate −7.02/0.02），post 略好（+10.11、+24.02，月 1/0）；回退 pre 输、post 持平；DSPX 最佳格 pre 好（+27.0、+21.3）但 post 大输（OKX +2.10/0.20、Gate +15.03/0.92，月 1/2、1/1）。压力费结论相同。

## 结论
**否决**：不改默认、不进纸面、无代码改动。经济先验 3/9，tune 段大幅输；回退同样；唯一 6/9 是非先验 DSPX 格，post 无改进（月 0/1），邻域崩塌，−60 天平移安慰剂反而更好，new8 post 大输。

## 勿重测（never retest by …）
不要通过改 s / L / k / z 窗口 / 侧 / 方向、在 COR1M / COR3M / COR9D / COR6M / COR1Y / DSPX / 隐含相关期限结构（COR9D−COR3M 等）之间互换或做比值 / 差值、改用 ICJ / JCJ / KCJ 旧版隐含相关指数、改用实现相关（成分股两两相关）或「隐含−实现」相关风险溢价、换纳指 / 罗素 / 欧洲成分股的隐含相关，或把它做成 1h「隐含相关跳升」事件的方式重测本族。

## 文件
- 脚本 `scratch/cboeimpcorr4h/{build,run,new8}.py`、`PRE_REGISTER.json`、`DEDUPE.md`、`run.log`、`new8.log`（研究脚本不推送）。
- 下一轮（短线）：从未测过的官方源做 1h 事件（先中英同搜查重；候选：OKX 官方 BTC / ETH 期权大宗成交或期权成交量 1h 冲击 → 8 币永续篮子，须先确认官方历史 ≥1 年，否则换题）。
