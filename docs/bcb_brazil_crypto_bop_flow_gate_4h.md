# 长线新族：巴西央行（BCB）官方月度国际收支「加密资产」交易（居民境外买币 / 净买入 / 稳定币占比）体制 → 默认 #1 4h 入场闸门（2026-11-28 ~22:30 PST，研究，不改默认；先验否决，非先验仅弱观察）

本文件是 docs/STRATEGY_FORMULAS.md 轮换日志同名一节的独立副本（STRATEGY_FORMULAS.md 超过 GitHub 连接器写入上限，只在本地追加）。

## 查重
`docs/STRATEGY_FORMULAS.md` 全部轮换记录、全部 `docs/*.md`（271 个）、`output/research_*.csv`（1,551 个）、`scratch/ROTATION_LOCK.txt` 检索 brazil / bcb / criptoativ / 29647 / balance of payments + crypto / copom / selic：**0 条**相关。不同于 `safe_fx_settlement_gate_4h`（中国居民一般性外汇结售汇 = 外汇转换压力；本族是一国官方统计的**加密资产专项**跨境买卖需求），也不同于稳定币供给（DefiLlama 流通量）、交易所稳定币链上流、Upbit / 韩国溢价、OKX 溢价等。ICI 周度基金流向本想先测，但 ici.org 对本机 403（不绕过），故换题。

## 数据（全部官方，不编造、不插值、不回补）
- BCB SGS 开放接口 `api.bcb.gov.br/dados/serie/bcdata.sgs.{N}/dados?formato=csv`：29647（加密资产合计净额）、29648（贷方 = 居民卖给境外）、29649（借方 = 居民向境外买入）、29644 / 29646（有对应负债的加密资产 = 主要是 USDT 等稳定币，净额 / 借方，2019-01 起）。单位百万美元，月度，2016-01 → 2026-10 共 130 个月，0 个日历缺口；原始文件 sha256 存 `scratch/brcrypto4h/SOURCE_SHA256.txt`。
- 只有当前版本（BCB 2024-07、2025-11 做过方法修订——只在资本账户 / 金融账户之间重分类，合计不变；小幅修订无法排除，已注明）。
- 可用时点：M 月值自 **M+2 月 1 日 00:00 UTC** 起用（BCB 对外部门统计一般在 M+1 月 25 日前后发布，再留约 5 天余量）。
- 特征（3 个月窗）：`buy = log1p(29649 的 3 月均值)`；`npur = −29647 的 3 月均值`（净买入）；`sshare = 29646 三月和 / 29649 三月和`（稳定币占买入比例；2022 起在 0.65 ~ 0.99）。官方表 `output/bcb_crypto_bop_official_monthly.csv`（不入库）。
- 价格：官方 OKX / Gate 4h 现货 + USDT 永续深缓存（至 2026-11-13 20:00 UTC），官方资金费；实费 perp maker 2 / taker 5.1 bps（现货 10），压力 perp 15.1 / spot 20 bps。

## 公式与预注册
flag = 1：`trend_n{6,12}` x > 近 n 月均值；`chg_n{3,12}` x − x(n 月前) > 0；`z24gt1` 24 个月 z > 1。3 序列 × 5 形式 × 5 侧（long_off / short_off / both / contra_both / cap_short_off，只拦新开 / 反手，已有同向仓不动）= **75 格**，任何 PnL 前 22:18 PST 锁定 `scratch/brcrypto4h/PRE_REGISTER.json`，sha256 `cd1996add088d9e5e354063ef379b488a68b8aaa02fb9a5dd4bb70f725ad970b`。
经济先验：巴西居民买币增加 = 本国加密需求上升 → 不新开空：`buy_trend_n12_cap_short_off`；回退 `npur_trend_n12_cap_short_off`。安慰剂 = 先验平移 ±30 / ±90 / +180 / −120 / +365 / −119 天。判定：9 片 Sharpe（深未见 <2024-10-21 / tune → 2026-03-05 / post → 2026-11-14 × OKX d8 2023-02→、Gate d8 2022-07→、OKX d7 无 BNB 2022-04→）+ post 月份 ≥6/9 两所更好才改默认。

## 结果（收益 % / 夏普；同脚本基线 OKX d8 深 +35.14 / 0.71、tune +85.08 / 1.47、post +59.90 / 2.23；Gate d8 深 −3.63 / 0.09、post +60.32 / 2.25；OKX d7 post +50.76 / 2.10）
- 占用率：buy / npur 各形式在 post 几乎全程 = 1（巴西买币 2025-09 起创新高），等于 post 全程禁空，而 post 默认书以空头赚钱。
- 先验 `buy_trend_n12_cap_short_off`：**0/9**。OKX d8 深 +10.63 / 0.38、tune +38.38、post **+13.43** / 1.07（月份 5/4）；Gate 深 −12.48、post +13.74；OKX d7 post +7.54。回退 `npur_trend_n12_cap_short_off` 同样 0/9（post 相同 +13.43 / +13.74）。8 个时移安慰剂 0–3/9。new8 未调参：先验 OKX post −2.19 vs 基线 +3.26，Gate −3.09 vs +16.36（压力费同向）。→ **先验 / 回退否决**。
- 非先验最好 `sshare_z24gt1_both`（稳定币占比异常高时不开多、不高时不开空）**8/9**：OKX d8 深 +31.07 / 0.75（收益略低于 +35.14）、tune +118.21 / 1.97、post **+70.72 / 2.57**（月份 4 / 2）；Gate d8 深 +6.28 / 0.22、tune +114.20、post **+71.21 / 2.58**（4 / 2）；OKX d7 深夏普 0.68 < 0.75、post +60.18 / 2.43（2 / 3）。压力费 OKX post +67.69 vs +55.94、Gate +68.21 vs +56.78。new8 未调参：OKX pre +30.08 vs +18.94、post +12.33 vs +3.26；Gate pre +28.97 vs +16.89、post +25.07 vs +16.36（压力费同向）。事后时移安慰剂（同 8 个平移）全部更差（post −1.7 ~ +49.7）。
- 但**邻域断崖**：z 阈值 0.75 / 1.25 → post 跌到 +39.53 / +9.94（OKX），0.5 深未见转负，1.5 post +13.4；同形式换 buy / npur 序列 4/9、post −53 pp。当前 z 在 0.95 ~ 1.11 之间来回（2026-10 / 11 生效 flag=1，2026-12-01 起 0），结果靠 1–2 次月度翻转；post 只有 6 个月有差异（4/2），达不到 ≥6/9。
- CSV：`output/research_bcb_brazil_crypto_bop_flow_gate_4h.csv`（主表 + 邻域 + 安慰剂 + 压力费）、`_new8.csv`、`_placebo.csv`（非先验事后时移）。

## 结论
先验 / 回退 **否决**；非先验 `sshare_z24gt1_both` 记 **弱观察（仅监控）**：通过安慰剂与 new8，但阈值 ±0.25 即崩、post 月份只 4/2、OKX d7 深未见夏普更差，未达强观察，**不改默认、不加代码、不上模拟盘**。若 2027 年再有 ≥6 个新月份数据，可只对这一格（不改参数）做一次样本外复核。
**勿重测**：改 n / z 窗口 / 阈值 k、改侧或方向、改 3 月窗为单月 / 6 月、改滞后（M+1 月 25 日 / M+2 月 15 日等），在 29641–29649 借方 / 贷方 / 净额 / 有无负债分项之间换序列，换 BRL 计价、换 BCB 其他国际收支科目（经常账户、证券投资、外汇流量 Fluxo cambial），或换成其他国家官方加密跨境统计 / 1h「BCB 发布日」事件来重开本族。
