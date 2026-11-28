# 短线：美国人口普查局零售销售初值公布（Advance Monthly Retail Trade，08:30 ET）1h 事件 → 8 币永续篮子（2026-11-28 ~05:45 PST）— 否决

结论：**否决，仅文档**。默认、纸面、代码均不变。

## 查重
- rg 了 docs/*.md、STRATEGY_FORMULAS 轮换日志、`output/research_*.csv`（1,436 个）：已测的 1h 公布日事件只有 CPI / 非农 / PPI（`us_macro_release_event_1h`）、PCE / GDP、初请失业金、Empire / 费城联储、FOMC 决议 / 纪要 / 讲话、中国 PMI 等；零售销售 RSAFS 只作为**月度水平 / 趋势 4h 闸门**测过（`us_real_activity_sentiment_gate_4h`，与 UMCSENT / INDPRO 同节，否决）。**没有**零售销售公布时刻的 1h 事件条目。频率每月 1 次（远低于已否决的 1h 吃单族）。

## 数据（只用官方，不编造、不回补）
- 信号：ALFRED（圣路易斯联储实时 vintage 档案，转载 Census 官方发布）`RSAFS`（零售及餐饮总额）与 `RSXFS`（不含汽车及零部件）全部 vintage 2020-06 → 2026-11-17。发布 = 最新参考月比上一 vintage **前进**的 vintage（年度修订 vintage 不算），各 77 次；公布时刻 08:30 ET。事件表 `output/retail_sales_releases_official.csv`。
- 指标（只用当次 vintage 自身数据）：value = 最新月环比 %；z_N = 相对此前 N 次发布（严格之前）的均值 / 标准差。
- 交易：OKX 官方 1h 永续默认 8 币 2022-01-29 → 2026-11-27 + 官方资金费；OKX 未调参 new8（LINK/LTC/DOT/TRX/BCH/ATOM/NEAR/UNI）；Gate 官方 1h 永续 d8 2025-09-24 →（Gate 1h 官方历史只到这里，只能做 gate_window）。入场 = 09:00 ET 那根 1h 开盘（公布后 30 分钟），持有 H 根后开盘离场，等权篮子 1×，重叠跳过。实费双边 taker 5.1 bps，压力 15.1 bps，含资金费。
- 分段：train = 深历史未见（< 2024-10-21）、test（→ 2026-03-05）、post（2026-03-05 →）、gate_window（2025-09-24 →）。

## 公式（78 格，`scratch/retailrel1h/PRE_REGISTER.json`，sha256 `68949c311c7517dcd75682ee722d25c5e6e6d7f109c28710b73cb2a9e1dea3e7`，05:30 PST 在任何 PnL 之前锁定）
- 意外格：series ∈ {rs, rsx} × N ∈ {6, 12} × k ∈ {0.5, 1.0} × 侧 × H ∈ {6, 24, 48}。`hyp_both`：z ≥ k（消费偏热 = 鹰派利率）做空篮子，z ≤ −k 做多；`strong_short` 只做偏热；`contra_both` 镜像。
- 反应格：r = 篮子 O[09:00 ET] / O[08:00 ET] − 1，follow / fade × H。
- 先验 `rs_z_N12_k1.0_hyp_both_H24`；回退 `rs_react_L1_follow_H24`。安慰剂：事件平移 ±24h / ±168h；同方向随机工作日 13/14 UTC 入场（先验 / 回退 500 次）。

## 结果（实费，每事件 bps；7 切片 = OKX d8 train/test/post、new8 train/test/post、Gate gate_window）
| 格 | d8 train | d8 test | d8 post | new8 train | new8 test | new8 post | Gate gw | 正切片 |
|---|---|---|---|---|---|---|---|---|
| 先验 rs N12 k1.0 hyp_both H24（n 5/3/3） | −117.5 | −170.5 | −157.2 | −83.3 | −177.6 | −258.3 | −156.2 | 0/7 |
| 回退 rs react follow H24（n 33/15/10，Gate 14） | −75.3 | +76.5 | −50.9 | −73.4 | +90.1 | −219.2 | −77.2 | 2/7 |
| 事后镜像 rs N12 k1.0 contra_both H48（n 5/3/3） | +165.3 | +201.4 | +220.8 | +113.9 | +179.7 | +580.4 | +221.3 | 7/7 |
| 镜像邻域 rs N12 k0.5 contra H24 | −91.4 | +85.2 | +48.1 | −89.9 | +90.5 | +99.6 | +46.6 | 5/7 |
| 镜像邻域 rs N6 k1.0 contra H24 | +41.7 | +184.0 | −55.6 | +76.5 | +136.3 | −73.7 | +11.6 | 5/7 |
| 基线 每次公布都做多 H24 | −82.6 | +38.7 | −23.1 | −112.4 | +76.4 | +27.4 | −23.7 | — |

- 先验 0/7：偏热做空、偏冷做多在所有切片都亏（压力费 −137 ~ −278 bps），随机同时段安慰剂分位 14–22%。回退 2/7，post 两所 −51 bps。
- 78 格里 4 格 7/7，全部是**非先验**；最好的是先验的镜像（偏热做多 / 偏冷做空，H48），但 5 年只有 11 次事件（post 3 次，Gate 也是同样 3 次），post 收益几乎全部来自 2026-09-16 一次（+640 bps），另两次 +30 / −8 bps；随机同时段安慰剂分位只有 74–87%（< 90）；k0.5 / N6 邻域 post 掉到 −56 ~ +48 bps；post 只有 3 个月有事件，不可能满足「post ≥ 6/9 个月」。rsx 同类 H48 test 段 −84 / −180 bps。
- 判定：先验、回退都失败，7/7 格是 78 格里事后挑出的小样本镜像，**否决**。不新增策略 / 影子子账本，无代码改动。

## 勿重测（never retest by…）
- 不要以改 N / k / H / 侧（hyp / contra / strong-only）/ 入场延迟、在 RSAFS / RSXFS / 控制组（零售不含汽车、汽油、建材、餐饮）/ 实际零售（RRSFS）之间互换或做差、改用修订值或预期差（非官方共识）、改用反应顺势 / 逆势、换 15m 入场、只取 OKX 或 Gate 的方式重测「美国零售销售公布 1h 事件」；同样不要换成 Census 其他月度公布（耐用品、新屋开工、批发 / 库存）作同类「美国实体数据公布 1h」替身。若要验证 contra_both N12 k1.0 H48，只能用 2026-12 起新的官方公布做前向（每月 1 次，样本累积很慢）。

## 文件
- `output/research_retail_sales_release_event_1h.csv`（4,992 行：78 格 × 实费 / 压力 × 3 个 universe × 分段，含平移 / 随机安慰剂与 always long/short 基线）；`output/retail_sales_releases_official.csv`（官方事件表）。不入库。
- 脚本：`scratch/retailrel1h/{fetch,build,prereg,run,analyze,an2}.py`（harness 复用 beapcegdp1h，不改仓库代码）。

## 下一轮（长线 4h）
- 换新族，长线 4h 默认书入场闸门（先查重）。
