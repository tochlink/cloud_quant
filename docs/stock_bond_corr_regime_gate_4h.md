# 长线：股债相关体制（S&P 500 × 10 年美债收益率滚动相关）→ 默认 #1 4h 入场闸门（2026-11-28 ~05:55 PST；否决，仅文档）

## 查重
`docs/STRATEGY_FORMULAS.md`、全部 `docs/*.md`、`output/research_*.csv` 文件名、`/workspace/scratch/*` 目录名中「股债 / stock-bond / equity-bond / SP500×DGS10 相关」0 命中。区别于已测：`us_equity_index_trend_gate_4h`（股指趋势水平）、`btc_nasdaq_corr_regime_gate_4h`（加密-美股相关）、`ust_yield_vol_gate_4h`（利率波动）、breakeven / 期限溢价 / 收益率曲线（利率水平）、`us_macro_risk_regime_gate_4h`（各序列趋势）。

## 想法
股债相关符号是宏观体制指标：S&P 500 日收益与 10 年美债收益率日变动正相关 = 增长驱动（债券对冲股票，利好风险资产）；负相关 = 利率 / 通胀冲击体制（收益率升 → 股票跌，高久期风险资产受压）。假设：利率冲击体制下拦新开多。

## 公式（因果）
- 数据：FRED `SP500`（2016-11-28 → 2026-11-25）、FRED `DGS10`（美联储 H.15，2014-01-02 → 2026-11-25）。两者同日都有值才配对，共 2,494 对（2016-11-29 → 2026-11-25）。
- `r_D = ln SPX_D − ln SPX_{D−1}`，`dy_D = (DGS10_D − DGS10_{D−1})×100` bp；`ρ_N(D)` = 最近 N 对的 Pearson 相关。
- 日 D 的值 **D+2 00:00 UTC** 才可用（H.15 次一工作日发布，保守），日频前向填充到 4h。
- flag=1（良性）：`lvl_nN`：ρ_N ≥ 0；`rel_n60`：ρ_60 ≥ 前 250 个 ρ_60 的均值；`chg_n60`：ρ_60(D) − ρ_60(D−20) ≥ 0。
- 用法（只拦新开仓，已持仓不动）：long_off（flag=0 拦新多）、cap_short_off（flag=1 拦新空）、both、contra_both（反向假设）。
- 预注册 20 格（`scratch/sbcorr4h/PRE_REGISTER.json`，sha256 `6303dfef27a6222e19a8ccc228e3cc9b03ae8de773d177e34b81e8ced321defa`，看 PnL 前锁定）：先验 `sb_lvl_n60_long_off`，回退 `sb_lvl_n120_long_off`。
- flag=1 占比：lvl_n60 深历史 0.24 / tune 0.62 / post 0.13；lvl_n120 0.19 / 0.87 / 0.06；chg_n60 0.55 / 0.43 / 0.54。

## 验证
同脚本基线（默认 #1 MA 50/150，4h），官方 OKX / Gate 4h 永续 + 现货信号 + 官方资金费，实费（永续 maker 2 / taker 5.1 bps）与压力费（现货 20 / 永续 15.1 bps）。切片：deep unseen（< 2024-10-21）、tune_pre（2024-10-21 → 2026-03-05）、post（≥ 2026-03-05）；OKX d8（2023-02→）、Gate d8（2022-07→）、OKX d7 去 BNB（2022-04→）= 9 片日 Sharpe 计分；另 untuned new8（2024-12-03 →）。

### 基线（实费，收益% / Sharpe）
| 计划 | deep unseen | tune_pre | post |
|---|---|---|---|
| OKX d8 | +35.14 / 0.71 | +85.08 / 1.47 | +72.37 / 2.47 |
| Gate d8 | −4.32 / 0.08 | +84.25 / 1.46 | +72.80 / 2.49 |
| OKX d7 | +54.92 / 0.75 | +92.93 / 1.56 | +60.37 / 2.32 |

### 关键格（实费）
| 格 | 9 片胜 | OKX d8 deep / tune / post | Gate d8 deep / tune / post | OKX d7 deep | post 月 好/坏 |
|---|---|---|---|---|---|
| 先验 lvl_n60_long_off | 3/9 | +3.27/0.20 · +92.34/1.56 · +50.27/2.15 | −11.81/−0.08 · +89.30/1.52 · +50.56/2.16 | +15.45/0.35 | 1/3 |
| 回退 lvl_n120_long_off | 4/9 | +16.36/0.47 · +95.99/1.59 · +50.27/2.15 | +9.25/0.27 · +93.82/1.57 · +50.56/2.16 | +29.84/0.54 | 1/3 |
| 非先验最佳 lvl_n60_cap_short_off | 8/9 | +40.29/0.82 · +95.52/1.73 · +73.71/2.51 | +0.28/0.14 · +102.04/1.78 · +74.13/2.52 | +23.55/0.44（输） | 1/0 |
| chg_n60_both | 6/9 | +42.54/0.93 · +51.86/1.16 · +84.64/2.80 | +15.22/0.36 · +56.80/1.22 · +85.38/2.82 | +70.30/0.96 | 4/2 |

- 压力费同向：cap_short_off OKX post +69.39/2.40 vs +68.03/2.36，Gate +70.29/2.42 vs +68.94/2.39；d7 deep +14.39 vs +41.68。
- 邻域（cap_short_off）：n40 8/9（post 同 1/0）、n180 7/9（post 月 0/1）、**n90 3/9**（deep OKX 0.40 vs 0.71、Gate −0.19 vs 0.08、tune 全输）→ 不稳定。
- 安慰剂（锚 lvl_n60_cap_short_off）：时移 +30d 6/9、−60d 6/9，其余 0–4/9；块洗牌 0–3/9。真实格只有 1 个月与基线不同，post 增益与 +30d 时移同量级。
- new8 未调（2024-12-03 起，实费 pre / post 收益% · Sharpe）：基线 OKX +25.45/0.68 · +9.54/0.65，Gate +23.27/0.65 · +23.39/1.27；cap_short_off OKX +0.64/0.17 · +3.06/0.31，Gate −1.02/0.12 · +15.93/1.00（全输）；先验 long_off OKX +39.57/0.92 · +10.84/0.74，Gate +37.50/0.90 · +25.33/1.39（月 3/1，但 d8 post 大输 −22 pp）；chg_n60_both OKX +10.71/0.41 · +11.54/0.88，Gate +9.12/0.38 · +24.94/1.48。

## 结论
**否决**，不实现、不进观察名单、不改默认、无代码改动、无纸面改动。先验 / 回退 post 双所都少约 22 pp（月 1/3）；唯一 8/9 是非先验 cap_short_off，但 post 体制几乎不触发（flag=1 仅 13%），post 只差 1 个月（1/0，远低于 ≥6/9），d7 深未见输、new8 双所 pre/post 全输、n90 邻域崩、+30d 时移安慰剂同样 6/9。chg_n60_both post 好看（+12 pp，月 4/2）但 tune 段双所少约 30 pp，属体制拟合。

**勿重测**：换 N / rel 窗口 / chg 滞后 / 阈值 / 方向；换 SPX↔纳指 / 道指、DGS10↔DGS2 / DGS30 / 实际利率 / 期限利差；改用滚动 β、Spearman 或 Kendall 相关；改用 TLT / IEF ETF 收益替代收益率变动。

## 文件
- CSV（不入库）：`output/research_stock_bond_corr_regime_gate_4h.csv`（20 格 + 13 安慰剂 + 3 邻域 + 压力费，165 行）、`output/research_stock_bond_corr_regime_gate_4h_new8.csv`。
- 脚本：`scratch/sbcorr4h/{mkpre,run,new8}.py`，原始数据 `scratch/sbcorr4h/{SP500,DGS10}.csv`。
