# 长线新族：W 根 4h 收盘价区间贴近度（价格距滚动最高 / 最低；George–Hwang 式 52 周高点邻近度的 4h 版）→ 默认 #1 4h 对称入场闸门（2026-11-29 ~01:00 PST；否决，仅文档，不改默认、不改纸面）

## 查重
本轮原定「TIC」：被 `fed_custody_gate_4h.md`「勿以换 TIC 重测」与 `mof_resident_foreign_bond_flow_gate_4h.md` 覆盖，不跑；G.19 已测。检索 docs/*.md、轮换日志、output/research_*.csv 文件名：「52 周 / George / nearness / 距新高」只有与本题无关的权益新高时长缩仓；入场乖离闸门（离 SMA150 的 ATR 数）、Donchian 突破作入场信号、回撤不对称闸门均不同——本族看的是价格相对 **长窗口（90/180/365 天）极值**的位置，只拦新开仓。

## 公式（因果，收盘已知，下根开盘成交）
NH_t = C_t / max(C，最近 W 根 4h，含当前)，NL_t = min(C，最近 W 根) / C_t。
- agree：NH < q 拦新开多；NL < q 拦新开空（只做靠近区间极值的方向）。
- anti：NH ≥ q 拦新开多（不追高）；NL ≥ q 拦新开空（不追低）。
只拦新开仓 / 反手；持仓、止损、离场、仓位不变。scope：coin 逐币收盘；bk 等权篮子指数。

## 预注册
36 格：scope {bk, coin} × W {540, 1080, 2190}(90 / 180 / 365 天) × q {0.7, 0.8, 0.9} × {agree, anti}。先验 ne_coin_W1080_q0.8_agree，回退 ne_bk_W1080_q0.8_agree。`scratch/nearext4h/PRE_REGISTER.json` sha 9b345843…（看 PnL 前锁定）。

## 数据与口径
官方 OKX / Gate USDT 永续 + 现货 4h（`scratch/cnmargin4h/deep`），官方资金费，同脚本基线（默认 #1），9 段 = OKX d8 / Gate d8 / OKX d7_noBNB × 深未见 / 调参 / post(≥2026-03-05) Sharpe；真实费用 + 压力 20/15.1 bps。new8 未跑（主证据已否决）。

## 结果（收益% / Sharpe）
基线 post OKX +72.37/2.47、Gate +72.80/2.49；深未见 OKX +35.14、Gate −4.32。
- 先验 ne_coin_W1080_q0.8_agree：0/9（post OKX +33.0/1.47、Gate +33.7/1.50，深未见 −3.0 / −38.7）；回退 ne_bk_W1080_q0.8_agree：0/9（post +60.5 / +61.4，Gate 深未见 −17.2）。agree 方向整体大幅跑输基线。
- 36 格最高 8/9 ne_coin_W540_q0.9_anti：post OKX +60.27/2.50（−12.1 pp）、Gate +60.80/2.52（−12.0 pp），post 月份 4 好 5 差（两所同），d7_noBNB 3/6；只有 Sharpe 因少交易略升，收益与月数都不过线。
- 次高 6/9：coin_W1080_q0.9_anti（post +71.9 / +72.2，月 4/5）、coin_W2190_q0.9_anti（OKX 月 5/4、Gate 6/3）、bk_W2190_q0.9_anti（Gate 月 8/0 但 d7_noBNB 1/6、Gate 深未见 −10.0）——均无一致。
- 邻域（围绕 coin_W2190_q0.9_anti）：W360/720/1440/2920、q 0.85/0.95 的 post 在 +52~+74% 间乱跳，Gate 深未见 −4.7~+16，无平台。
- 安慰剂（围绕 bk_W540_q0.8_agree，时移 ±30/60/180/365 天 + 5 次块洗牌）：随机时点深未见 −46~+135、post 24~81，说明单格差异在噪声范围内。

## 结论
否决：先验 0/9、回退 0/9；最高格 8/9 靠少交易抬 Sharpe，收益 −12 pp、post 月 4/5（未达 ≥6/9），邻域塌缩。默认 / 纸面 / 代码均不变。
**永不再测**：改 W / q / scope / agree↔anti 方向，或同族变体（距 N 日高低、52 周高 / 低邻近度、百分位化区间位置、随机指标 %K 位置、ATH 距离、1d/1w 周期）。
CSV：`output/research_range_nearness_extreme_gate_4h.csv`（213 行，不入库）；脚本 `scratch/nearext4h/run.py`。
