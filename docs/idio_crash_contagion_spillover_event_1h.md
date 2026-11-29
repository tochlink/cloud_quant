# 短线新族：单币特质冲击跨币传染 / 轮动（币 − 其余币 1h/4h 收益 z）→ 交易「其余币」等权篮子 1h 事件（2026-11-28 ~23:40–00:20 PST，研究；先验否决，非先验镜像弱观察 → 影子 #28 纸面）

## 查重
- rg `spillover / contagion / 传染 / 外溢 / 溢出 / ex-coin / 其余币 / leave-one-out` 于 docs/STRATEGY_FORMULAS.md、docs/*.md、`output/research_*.csv`（约 1,560 个）、ROTATION_LOCK 与记忆：无「单币特质冲击 → 交易其余币」测试。
- 最近邻且不同：`idiosyncratic_shock_1h`（交易**被冲击币本身**，L24/72 原始 % 阈值；对冲腿从未单独评估）、`15m_btc_impulse_alt_catchup`（领头者固定为 BTC、15m）、`basket_flash_crash_rebound_1h` / `basket_meltup_event_1h`（篮子整体冲击）、`cs_dispersion_herding_shock_event_1h`（截面离散度统计量）、`ethbtc_relative_shock_event_1h`（ETH/BTC 比值）。

## 机制（看 PnL 前锁定）
单个币出现极端特质波动时其余币尚未反应。跨币保证金账户、做市商、基金按整本书再平衡有滞后：单币暴跌 → 被迫降杠杆，其余币随后跟跌（LUNA / FTT / SOL-FTX 式**传染**，follow）；单币暴涨 → 浮盈轮动进其余币。fade = 资金从冲击币撤向其余币的避险 / 轮动。每次冲击只做一笔多币篮子、持有 1–2 天 → 单笔边际须结构性地大（几十 bps），不是 1h 被手续费吃掉的微小边际。

## 公式（`scratch/contagion1h/PRE_REGISTER.json`，sha256 `c27eb710…fe2d9cca`，PnL 前 23:40 PST 锁定 48 格）
- `r_j = ln(C_j,i / C_j,i−L)`（官方 1h 永续收盘，L ∈ {1, 4}）；`e_j = r_j − mean_{k≠j} r_k`（同池其余 ≥5 币有效）；`σ_j` = e_j 在 i−168…i−1 的标准差（≥120）；`z_j = e_j / σ_j`。
- 冲击：side down `z ≤ −k` / up `z ≥ k` / both `|z| ≥ k`，k ∈ {4, 6}；同一根多币触发取 |z| 最大者；q = sign(z)。
- 方向：follow（其余币篮子方向 = q，传染 / 轮动跟随）/ fade（−q）。
- 交易：同池**除冲击币外**全部币等权，第 i+1 根开盘吃单入场，持有 H ∈ {24, 48} 根后开盘离场；同池一次一个篮子；计官方资金费。
- 先验 `L4_k4_down_follow_H24`（单币 4h 特质暴跌 → 其余币做空 1 天）；回退 `L1_k6_down_follow_H24`。
- 同脚本基线：SELF（同一事件改做冲击币本身）；RAND（同段同笔数随机时点、随机剔除一币，200 次）；±168 / ±336h 平移；邻域 k±1、L 2/8、H 12/36/72（只报告不择优）。
- 8 槽：OKX d8 deep(<2024-10-21) / test(→2026-03-05) / post、OKX 未调参 new8 三段、Gate d8 post、Gate 全窗（2025-09-24 起）。可用 = 8/8 实费均值 > 0。

## 数据
OKX 官方 1h USDT 永续 d8（BTC ETH BNB SOL XRP ADA DOGE AVAX）与未调参 new8（LINK LTC DOT TRX BCH ATOM NEAR UNI）2022-01-29 → 2026-11-27 19:00 UTC；Gate 官方 1h 永续 d8 2025-09-24 → 2026-11-27；OKX / Gate 官方资金费。实费 taker 5.1 bps/边，压力 15.1 bps/边，maker 2 bps 只作敏感性。无模拟、无回补、无现货替代。

## 结果（`output/research_idio_crash_contagion_spillover_event_1h.csv`，2,512 行；每笔净 bps，括号笔数）
- **先验 L4_k4_down_follow_H24 3/8 → 否决**：OKX d8 −25.6(118) / −29.0(67) / +17.4(49)；new8 −76.2 / +40.6 / −129.5；Gate post −20.8、全窗 +1.4；随机分位 new8 deep 1、post 2；SELF 全负。
- **回退 L1_k6_down_follow_H24 0/8 → 否决**（OKX d8 −27.0 / −32.7 / −40.3，new8 −100 / −59 / −151，Gate post −75）。传染（单币暴跌 → 其余币跟跌）在两池三段都不成立；方向反而是其余币反弹。
- 48 格中 8/8：L4_k4_up_follow_H48、L4_k6_up_follow_H24、L4_k6_up_follow_H48、L1_k6_down_fade_H24、L1_k6_down_fade_H48（都是「做多其余币」）。
- **最好非先验 L4_k6_up_follow_H48**（单币 4h 特质急涨 z≥6 → 做多其余 7 币 48h）8/8：
  - OKX d8 +118.6(97, t 2.63) / +218.9(34, t 2.15) / +51.9(23, t 0.46)；new8 +97.3(95, t 2.13) / +117.2(38) / +48.4(21)；Gate post +53.9(23)、全窗 +71.7(33)。
  - 压力费 post OKX +31.9、Gate +33.9；maker 敏感性 post +58.1 / +60.1。
  - 随机时点分位：OKX d8 97.5 / 99 / 82，new8 98.5 / 86.5 / 76.5，Gate 全窗 98 / post 78.5。
  - 邻域：k5 8/8（post +48.3 / new8 +56.7 / Gate +43.6）、L2 8/8、H36 / H72 8/8、k7 与 L8、H12 各 7/8。
  - 平移安慰剂多数槽更差（−168h 几乎全负；+336h 在 d8 test / new8 post 也为正）。SELF：同事件做多急涨币本身 d8 post −159、Gate post −157 → 边际来自其余币。
  - **弱点**：post 收益几乎全来自 2026-08-19 SOL 急涨后一笔（+2,089 bps），去掉后 OKX d8 post 均值 −40.7 bps、中位数 −61.9（Gate −38.8 / −59.8，new8 −7.5）；post 月份 3/9；post 随机分位 76–82（<90）。
- 另一 8/8 `L1_k6_down_fade_H48`（单币 1h 特质暴跌 → 做多其余币）：post 只有 16 笔，SELF（做多暴跌币本身）同样为正、深段更大 → 属「急跌后全体反弹」，与已否决的特质冲击 / 投降族重叠，不选。

## 结论
- 先验（传染做空）与回退否决。非先验镜像 `L4_k6_up_follow_H48` 满足预注册「弱观察」（8/8、压力费 post 两所 >0、平移 / 随机安慰剂多数被击败、邻域稳），但 post t 0.46、月份 3/9、post 靠单笔 → **不是强观察，不改默认**。
- 按 kean 要求加入纸面前向检验：影子子账本 **#28 idio_pump_rotation_1h**（`qtw/rotation_shadow.py`，默认关，`QTW_SHADOW_ROTATION=1` 只在 8788 打开；OKX 官方 1h 已收盘 K 线，触发后下一根按 OKX 实时价开多其余 7 币，每币 0.125× 权益，48h 吃单平仓；测试 `tests/test_rotation_shadow.py` 含与研究脚本官方数据逐位对齐）。复核标准：2027-03 前新增 ≥15 笔、均值 > +50 bps 且去掉最大一笔仍 > 0，才申请升级。
- 勿重测：不要通过改 L / k / H / side / follow↔fade、换池（16 币合池 / 只 alt）、改 z 窗 / 原始 % 阈值、改成被冲击币本身或对冲版、改用 15m / 4h、用成交量或资金费确认来重测「单币特质冲击 → 其余币」这一机制；只能用 #28 的前向纸面数据复核。
- 文件（不入库）：`output/research_idio_crash_contagion_spillover_event_1h.csv`；脚本 `scratch/contagion1h/{prereg,run,analyze,supp}.py`、`PRE_REGISTER.json(.sha256)`、`events_all.csv`、`rand_placebo.csv`。
- 下一轮（长线）：新官方数据源 4h 默认书入场闸门（先查重）。
