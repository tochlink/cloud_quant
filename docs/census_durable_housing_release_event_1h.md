# 短线：美国人口普查局耐用品订单初值 / 新屋开工公布（08:30 ET）1h 事件 → 8 币永续篮子（2026-11-28 ~07:25 PST）— 否决

结论：**否决，仅文档**。默认、纸面、代码均不变，不加影子子账本。

## 查重（含一处事后发现的问题，如实记录）
- 已测：耐用品订单 DGORDER / NEWORDER、新屋开工 HOUST 只作为**月度趋势 4h 闸门**（`durable goods M3` 2026-11-28 00:35 否决、`HOUST_chg_n90` 否决）。1h 公布时刻事件在 docs / output / ROTATION_LOCK 没有条目（`us_macro_release_event_1h` 只覆盖 CPI / 非农 / PPI）。
- **问题**：跑完回测后才注意到 `retail_sales_release_event_1h.md` 的「勿重测」一句明确写了「不要换成 Census 其他月度公布（耐用品、新屋开工、批发 / 库存）作同类『美国实体数据公布 1h』替身」。本轮因此**按规则属于重复**，只是在跑完后发现；结果同样否决，作为记录保留，并把本族追加进勿重测。

## 数据（官方，不编造、不回补）
- ALFRED（圣路易斯联储实时 vintage，转载 Census）`DGORDER`、`NEWORDER`（各 78 次）、`HOUST`（75 次），2020-06 → 2026-11-25。发布 = 最新参考月比上一 vintage 前进的 vintage；08:30 ET；事件表 `output/census_dg_hs_releases_official.csv`。value = 最新月环比 %，z_N = 相对此前 N 次发布。
- 交易 / 分段 / 费率与零售销售同节（OKX d8 2022-01-29 →、OKX new8、Gate d8 2025-09-24 →；入场 09:00 ET 1h 开盘；实费 5.1 / 压力 15.1 bps，含资金费）。train = <2024-10-21，test → 2026-03-05，post → 2026-11-28。
- 注意：DGORDER 与 NEWORDER 同一天公布，事件日期重合，不是独立样本。

## 公式（114 格，`scratch/durablerel1h/PRE_REGISTER.json`，sha256 `9f5613d73bca7e1fcaf623650df57c775c5d33947d3c8ae3e3b3a6f1a333742a`，任何 PnL 之前锁定）
- series {dg, nwo, hs} × N {6,12} × k {0.5,1.0} × {hyp_both(偏热做空 / 偏冷做多), strong_short, contra_both} × H {6,24,48} = 108；反应格 dg react follow/fade × H = 6。
- 先验 `dg_z_N12_k1.0_hyp_both_H24`；回退 `dg_react_L1_follow_H24`。

## 结果（实费，bps / 事件；7 切片 = OKX d8 train/test/post、new8 train/test/post、Gate gate_window）
| 格 | d8 train | d8 test | d8 post | new8 train | new8 test | new8 post | Gate gw | 正切片 |
|---|---|---|---|---|---|---|---|---|
| 先验 dg N12 k1.0 hyp_both H24（n 14/4/1） | +56.1 | +0.6 | −36.6 | +30.5 | −52.6 | −19.6 | −38.6 | 3/7 |
| 回退 dg react follow H24（n 32/16/10） | −18.5 | +132.9 | −122.2 | −6.7 | +54.0 | −101.7 | −20.7 | 2/7 |
| 非先验 dg N6 k0.5 hyp_both H24（n 17/7/3） | +46.3 | +89.6 | +65.6 | +6.5 | +21.7 | +44.5 | +52.8 | 7/7 |
| 非先验 nwo N6 k1.0 strong_short H6（n 6/3/1） | +149.8 | +48.7 | +251.7 | +174.6 | +32.1 | +226.9 | +252.8 | 7/7 |

- 114 格中 3 格 7/7，全部非先验：dg N6 k0.5 post 只有 3 次事件（t 0.24），邻域 N12 k0.5 post −189、N6 k1.0 post −189；nwo strong_short H6 post / Gate 只有 **1** 次事件（同一天），train / test t 1.5 / 0.6，邻域 N6 k0.5 只有 3/7；随机时段安慰剂分位 58–94%（<95）；±24h / ±168h 平移后 post 反而更好（如 dg 7/7 格 +168h post +257）。先验、回退都失败；post 月份不可能 ≥6/9。
- 基线（每次公布都做多 / 空）：H48 做多 post +88 / +50 / +80，说明窗口本身有方向漂移，非公布信息。

## 勿重测
- 不要以改 N / k / H / 侧 / 延迟、在 DGORDER / NEWORDER / HOUST（及 PERMIT、新屋销售 HSN1F、工业产出 INDPRO、UMCSENT、JOLTS、贸易差额）之间互换、改用修订值或预期差、改用反应顺势 / 逆势、只取 OKX 或 Gate 的方式重测「美国 Census / Fed 月度实体数据公布 1h 事件」。

## 文件
- `output/research_census_durable_housing_release_event_1h.csv`（7,422 行，含压力费、±24h/±168h 平移、随机安慰剂、always long/short 基线）；事件表 `output/census_dg_hs_releases_official.csv`；脚本 `scratch/durablerel1h/{fetch,build,prereg,run,analyze}.py`（复用 retailrel1h harness）。不入库。
