# 尾部变厚（滚动超额峰度分位）1h 事件 → 8 币永续（短线，2026-11-28 PST，否决）

- 查重：docs/STRATEGY_FORMULAS.md、docs/*.md、output/research_*.csv（1,479 个）中无「峰度 / kurtosis / 尾部厚度事件」的已测记录（`kurtosis` 0 命中）；与已拒的 vol-of-vol 仓位、波动冲击、跳跃占比（intraday_jump_share）、篮子已实现偏度冲击不同：本族只用 1h 收益 168 根滚动**超额峰度**相对前 2160 根自身历史的分位作为触发。
- 公式：r = 1h 对数收益（BTC，或 8 币对数收盘均值）。K_i = 截至第 i 根的 168 根超额峰度（pandas 无偏）；pct_i = 前 2160 个 K 中 ≤ K_i 的占比。事件：pct_i ≥ q（90 / 95 / 98%）且距上次事件 ≥ 48 根；dv = sign(c_i − c_{i−24})；contra 交易 −dv，follow 交易 +dv。下一根开盘等权 8 币永续（总名义 1×），持有 H = 12 / 24 / 48 根，持仓期不重复触发；吃单 5.1 bps/边（压力 15.1）+ 官方资金费。
- 预注册（任何 PnL 之前，PRE_REGISTER.json sha256 378f33fb…）：36 格 = 序列 2 × q 3 × 方向 2 × H 3；先验 basket_q95_contra_H24，备选 basket_q90_contra_H48。
- 数据：OKX 官方 1h USDT 永续（deep1h，2022-01-29→2026-11-27）、未调参 new8、Gate 官方 1h d8（2025-09-24→）、官方资金费。分段 train（<2024-10-21，深度未见）/ test / post（2026-03-05 起）。
- 结果（output/research_tail_thickening_kurtosis_event_1h.csv，实费，bps/笔）：36 格中仅 1 格 8/8 为正：basket_q95_contra_H12（OKX d8 train/test/post +13.2 / +77.8 / +9.5，n = 45 / 16 / 11；post t = 0.2；压力费 −6.8 / +57.8 / −10.5；post 月份 2/9，Gate 2/9；随机时点安慰剂分位 76.5 / 88.5 / 62.5）。先验 basket_q95_contra_H24：OKX train +22.6 / test +64.0 / post −59.0，仅 4/8；备选 basket_q90_contra_H48：0/8（−57.6 / −46.7 / −88.2）。邻域不稳：q90_H12 −7 / −26 / −87，q95_H24 post −59，q95_H48 post −88；仅 q98_H12 为 −4 / +47 / +37（n 34 / 9 / 10）。时移安慰剂噪声同量级。
- 结论：**否决**，不实现、不加纸面影子、不改默认。post 优势的正负随 H 和 q 翻转，样本仅 8–18 笔。
- 不再重测：不要通过改 K 窗口 / 分位窗口 / q / H / 方向、改用偏度或 Hill 尾指数、BTC 或篮子换序列来重测本族。
