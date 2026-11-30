# 长线候选：FDIC BankFind 银行倒闭事件 → 默认 #1 4h 入场闸门（2026-11-29 ~22:20–22:35 PST，可行性检查，不可检验 → NOTHING_NEW）

- 想法：FDIC 官方 BankFind 倒闭银行列表（`https://api.fdic.gov/banks/failures`，旧地址 banks.data.fdic.gov 已 301 跳转）作为银行业压力体制：倒闭公告日（FAILDATE，通常周五晚美东宣布，按下一 UTC 日 00:00 才使用）后 W 天拦新开多 / 翻向。只拦新开仓。
- 查重（中英文同搜：FDIC / bank failure / 银行倒闭 / 银行危机 / banking stress / 银行压力 / primary credit / discount window / 贴现窗口 / financial stress / 金融压力 / credit spread / BTFP / H.8；docs/*.md + docs/STRATEGY_FORMULAS.md + 1,621 个 output/research_*.csv）：没有完成过的 FDIC 研究；`docs/market_profile_value_area_80pct_event_1h.md` 和 `docs/weekend_range_breakout_event_1h.md` 已经以「事件太少」放弃 FDIC。最接近的已测族：`fed_backstop_lending_gate_4h`（H.4.1 一级信贷，弱观察 → 纸面 8799；勿重测含 BTFP / 贴现窗口）、`financial_stress_credit_gate_4h`（NFCI / STLFSI / HY OAS，否决）、`h8_bank_loan_growth_gate_4h`、`mmf_h8_cash_gate_4h`、`sloos_credit_gate_4h`、`fed_h15_cp_spread_gate_4h`。
- 官方数据（2026-11-29 拉取，`scratch/fdic4h/fdic_failures_2019plus_official.csv`）：2019-01-01 → 2026-11-29 共 21 家倒闭、20 个不同日期；资产 ≥ 10 亿美元的只有 4 家（SVB 2023-03-10、Signature 2023-03-12、First Republic 2023-05-01、Republic Bank 2024-04-26）。

| 区段 | 倒闭数 | 不同日期 | 资产 ≥ 10 亿美元 |
|---|---|---|---|
| Gate d8 窗口 2022-07 → 2026-11-29 | 13 | 13 | 4 |
| OKX d8 窗口 2023-02 → 2026-11-29 | 13 | 13 | 4 |
| deep unseen → 2024-10-21 | 7 | 7 | 4 |
| tune_pre 2024-10-21 → 2026-03-05 | 3 | 3 | 0 |
| post 2026-03-05 → 2026-11-29 | 3 | 3 | 0（最大 3.06 亿美元） |
| new8 窗口 2024-12 → | 6 | 6 | 0 |

## 结论：不可检验，NOTHING_NEW（没有预注册，没有看 PnL）
1. 加密数据窗口里只有 13 个事件日期，低于约 15 个的最低门槛；post 段只有 3 家小银行倒闭（2026-05-01、07-10、07-17），没有系统性事件，「post ≥ 6/9 个月更好」的默认标准无法评估。
2. 唯一的系统性事件簇（2023-03 → 05 的 SVB / Signature / FRB）就是一级信贷 + BTFP 飙升的同一次银行业压力事件，已被 `fed_backstop_lending_gate_4h`（8799）覆盖；按同机制处理。
3. 事件过少，任何 W / 资产阈值都只能落在同一段 2023 年行情上，安慰剂（平移日期）没有分辨力。

## 勿重测
- 不要改窗口 W、资产 / 损失（COST）阈值、只算大银行，也不要改用 FDIC 问题银行名单（季度 QBP，每年 4 个点）、州监管关闭或信用社（NCUA）倒闭来重测；
- 只有加密数据窗口里出现 ≥ 15 个新的独立倒闭日期、且至少包含 1 个 post 段系统性事件时才重开。

## 文件
- `output/research_fdic_bank_failure_gate_feasibility_4h.csv`（按区段计数 + VERDICT 行；output 不入库）。
- `scratch/fdic4h/fdic_failures_2019plus_official.csv`（官方 API 原始 CSV）。
- 备选短线新想法：中英文查重后没有找到（doji / 十字星 = absorption_volume_no_progress 放量无进展 + 插针族；吞没 / 锤子 = 2026-11-14 日线反转形态已否决；内包线 / NR7 = 1h squeeze breakout + K 线形态闸门；tick size / 限价档没有官方历史）。见 `scratch/dedupe_20261129_2222/DEDUPE.md`。
