# 长线新族：BLS 官方平均时薪工资增速（实时 vintage）→ 4h 默认书 #1 入场闸门（2026-11-28 ~03:35 PST，研究，不改默认；否决）

## 查重
- `rg wage / 工资 / 时薪 / hourly earnings / CES0500000003 / AHETPI / FRBATLWGT / ECI`（docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv）：0 条。
- 区别于：JOLTS 劳动力闸门（`jolts_gate_4h`，勿重测清单不含时薪）、联储政策利率 + 失业率 / 萨姆（`fed_policy_labor_cycle_gate_4h`）、初请失业金体制、CPI 通胀体制（消费价格，不是工资）、CPI / 非农 / PPI 1h 公布事件（只测公布时点，从未用时薪趋势）。

## 数据（官方）
- BLS 就业形势报告平均时薪，经 ALFRED（圣路易斯联储实时 vintage 档案）：`CES0500000003`（私营部门全体，188 个 vintage 2011-03-04 → 2026-11-06）、`AHETPI`（生产 / 非管理岗，329 个 vintage 1999-08-06 → 2026-11-06）。vintage 日 = BLS 发布日（08:30 ET），V+1 00:00 UTC 起用，日频前向填充到 4h。
- 每个 vintage 只用自身序列（实时、无修订前视）；2025 年政府停摆：9 月数据延至 2025-11-20 发布、10 月单独数据缺失（官方原样，不回补）。
- 最新（2026-11-06 发布，10 月）：全体时薪 38.00 美元，同比 3.07%，3 月年化 3.81%；生产岗 32.75，同比 3.26%。
- 官方月度表：`output/bls_ahe_wage_official_monthly.csv`（不入库）。

## 公式（PnL 前锁定 `scratch/wage4h/PRE_REGISTER.json`，sha256 fe3a0ea7…38e5，40 格；文件内 locked_at 字段误写为 03:45，实际锁定约 03:30 PST，早于任何回测）
- `yoy = 100·(ln X_t − ln X_{t−12})`，`ann3 = 400·(ln X_t − ln X_{t−3})`。flag = 1 表示「降温」（鸽派、利好）：
  - `yoytrend_n6 / n12`：yoy ≤ 最近 n 个 yoy 均值；`yoychg_n3`：yoy − 3 个月前 yoy ≤ 0；`ann3_vs_yoy`：ann3 ≤ yoy；`yoy_le4`：yoy ≤ 4%。
- 侧：long_off（升温拦新多）/ cap_short_off（降温拦新空）/ both / contra_both（反向假设）。只拦新开仓，已有同向仓保留；出场 / 止损不变。
- 先验 `ahe_yoychg_n3_long_off`（时薪同比 3 个月内上升 → 鹰派 → 不开新多）；回退 `ahetpi_yoytrend_n12_long_off`。

## 验证
- 同脚本 `qtw.backtest.run_backtest` 默认 4h 书（双均线 50/150，8 币永续），官方 OKX / Gate 4h 现货信号 + 永续执行 + 官方资金费；OKX d8（2023-02-01 起）、Gate d8（2022-07-01 起）、OKX d7 去 BNB（2022-04-01 起）；分段 deep_unseen < 2024-10-21、tune_pre → 2026-03-05、post → 2026-11-23；真实费率（永续 taker 5.1 bps），压力 15.1 bps。未调参 new8（官方 4500 根）。安慰剂 ±30/±60/180/−120/±365 天平移 + 5 次 30 天块打乱；邻域 yoy 阈值 3/3.5/4.5/5%。

## 结果（Sharpe；基线 OKX d8 深 0.71 / 调 1.47 / 后 2.49（+72.98%），Gate d8 0.08 / 1.46 / 2.51（+73.40%））
| 格 | 9 切片胜 | OKX d8 深 / 调 / 后 | Gate d8 深 / 调 / 后 | 后段月份 |
|---|---|---|---|---|
| 先验 ahe_yoychg_n3_long_off | 0/9 | 0.22 / 1.23 / 2.49 | −0.18 / 1.19 / 2.51 | 0/0（post 不触发） |
| 回退 ahetpi_yoytrend_n12_long_off | 4/9 | 0.71 / 1.60 / 2.49 | 0.11 / 1.59 / 2.51 | 0/0（post 不触发） |
| 最好 ahe_yoy_le4_cap_short_off（非先验） | 5/9 | 0.80 / 1.53 / 1.05（+13.4%） | 0.16 / 1.54 / 1.07（+13.7%） | 5/4 |
- post 段工资增速一直在降温（flag=1 占 80–100%），long_off 类格 post 与基线完全相同；凡在 post 起作用的格（cap_short_off / both）post 收益从 +73% 跌到 +7 ~ +14%。
- 安慰剂：−60 天平移 5/9，与最好真实格持平；块打乱 3/9。邻域 le3 0/9、le3.5 3/9、le4.5 / le5 2/9。
- new8 未调参：先验 / 回退 pre 段收益更好（OKX +42.7 / +46.1 vs +33.7；Gate +39.9 / +37.9 vs +26.3，压力费仍好），但 post 完全不触发；deep 集先验大输，不能弥补。

## 结论
**否决**，不实现、不进观察名单、默认 / 纸面 / 代码不变。CSV：`output/research_bls_wage_growth_gate_4h.csv`、`output/research_bls_wage_growth_gate_4h_new8.csv`（不入库）；脚本 `scratch/wage4h/{fetch,build,run,new8}.py`。

## never retest by
改 n / 阈值 / 侧，在 CES0500000003 / AHETPI 之间互换、做差或合成，改用实际时薪（除以 CPI）、周薪、分行业时薪、亚特兰大联储工资追踪（FRBATLWGT*）、ECI / 单位劳动成本，修订后最新值代替实时 vintage，改发布滞后，或做 1h 发布事件 / 1d 版本、换交易所 / 换币池来重试这个「美国工资增速闸门」机制。
