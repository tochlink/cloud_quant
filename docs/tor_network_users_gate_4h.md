# 长线新族：Tor 网络官方日活用户（直连 relay / 网桥 bridge）体制 → 默认 #1 4h 入场闸门（2026-11-29 ~13:00–13:15 PST，研究，否决）

- 想法：Tor Project 官方 metrics（metrics.torproject.org）估算的全球每日 Tor 用户数，代表隐私 / 翻墙 / 资本管制规避需求。直连用户（relay）与网桥用户（bridge，主要来自受审查地区）上升 = 规避需求上升，假设对加密资产偏多 → 拦新开空；只拦新开仓与翻向，已持仓、止损、离场、仓位、执行不变。
- 查重（中英同查）：`tor / torproject / Tor metrics / onion / 洋葱 / 网桥 / bridge users / 隐私需求 / 审查` 在 docs/STRATEGY_FORMULAS.md、docs/*.md、约 1,600 个 output/research_*.csv、ROTATION_LOCK、记忆库均无机制命中（仅 DOJ 爬取页正文出现 onion 一词，无关）。本轮先排除了任务给的三个候选：CFTC COT（`cftc_cot_positioning_gate_4h` 等已测）、OKX 永续上市数增长（`perp_listing_pace_gate_4h` 已测）、止损后再入场（`reentry_after_stop` / `stop_reentry_rules` / `reentry_confirm_after_stop` 已测）。已测且不同：Wikipedia / GDELT / HN 关注度、github / npm 开发活跃、钱包用户数、链上活跃度、各类宏观闸门。
- 数据（仅官方）：`userstats-relay-country.csv` 与 `userstats-bridge-country.csv`（country=all），2019-06-01 → 2026-11-27；官方缺日 relay 97 天 / bridge 65 天保持 NaN（不插值、不补数），取 log(users)。日 D 的值从 D+3 00:00 UTC 起可用（官方约 D+2 发布），ffill 到 4h 开盘；NaN 放行。日序列 `output/tor_users_official_daily.csv`。OKX / Gate 官方 USDT 永续 4h K 线与官方资金费（`scratch/cnmargin4h/deep`，到 2026-11-23），new8 用 `qtw.market.cache` 官方 4h K 线。无 mock / 合成 / 现货替代永续。
- 公式：x = log 用户数（日历日）。trend_nN：x > 近 N 日均值（min_periods 0.8N）；chg_nN：x − x[N 日前] > 0；z180gtK：(x − 180 日均值)/180 日标准差 > K（min_periods 144）。侧别：long_off（flag=1 拦新多）/ short_off（flag=0 拦新空）/ both / contra_both / cap_short_off（flag=1 拦新空）。
- 预注册：2 序列 {relay, bridge} × 6 形式 {trend30/90/180, chg7/30, z180>1} × 5 侧 = **60 格**，PRE_REGISTER sha256 `5c617482…04be`，2026-11-29 13:02:06 PST 在任何 PnL 前锁定；先验 `bridge_trend_n90_cap_short_off`，回退 `relay_trend_n90_cap_short_off`。健全格（不拦截）与基线逐位一致（OKX d8 439 笔 +35.14% / 0.71 …）。
- 切片：OKX d8（2023-02-01 起）/ Gate d8（2022-07-01 起）/ OKX d7_noBNB（2022-04-01 起）× 深未见（< 2024-10-21）/ 调参段（→ 2026-03-05）/ post（→ 2026-11-23）日度 Sharpe = 9 槽；post 逐月对基线。费率：永续 taker 5.1 bps（maker 2 bps 不适用，默认市价）+ 官方资金费；压力档现货 20 / 永续 15.1 bps。
- 基线（同脚本）：OKX d8 深 +35.14% / 0.71、调参 +85.08% / 1.47、post +72.98% / 2.49；Gate d8 深 −4.32% / 0.08、调参 +84.25% / 1.46、post +73.40% / 2.51；OKX d7 深 +54.92% / 0.75、post +60.96% / 2.34。

## 结果（output/research_tor_network_users_gate_4h.csv 249 行；_supp.csv 安慰剂 / 健全格；_new8.csv）
- **先验 bridge_trend_n90_cap_short_off：0/9，大幅变差**：post OKX +31.05% / 1.42（基线 +72.98% / 2.49）、Gate +31.61% / 1.44（+73.40% / 2.51）、d7 +25.86% / 1.28；深未见 OKX +22.71 vs +35.14、Gate −5.23 vs −4.32；new8 也更差（OKX post +3.92% vs +11.63%，Gate +17.07% vs +25.69%）。
- **回退 relay_trend_n90_cap_short_off：1/9**：post OKX +68.17% / 2.41、Gate +69.19% / 2.44，月份 1/3（三本书同），深未见 OKX / Gate / d7 Sharpe 全低于基线。new8 好看（OKX post +22.04% / 1.36 vs +11.63% / 0.78）但主书不成立。
- 60 格最高仅 6/9：`bridge_z180gt1_cap_short_off` post OKX +76.00% / 2.57、Gate +76.81% / 2.60（+3.0 / +3.4 pp），但 post 月份仅 3/4、3/4、2/2（远低于 6/9），调参段 Sharpe 大幅变差（OKX 1.17 vs 1.47、Gate 1.23 vs 1.46）；`relay_trend_n30_short_off` 6/9 但 post 收益更低（−2.2 / −1.1 pp）、深未见 Gate −22.93 vs −4.32。
- 邻域（z 阈值）：z0.5 7/9（post ≈ 基线）、z0.75 6/9、z1.25 8/9（post +4.7 / +5.0 pp，但月份 2/4、2/5、1/3）、z1.5 6/9（post 略差）→ 收益差仅几个百分点、月份全输。
- 安慰剂（最佳格平移）：**−90 天平移 9/9（post +2.5 / +3.0 pp、月份 4/3、6/1）、+180 天 5/9（post +12.5 pp）**，z1.25 的 +180 天平移 8/9（post +12.3 pp）——平移后的假信号与真实信号一样好甚至更好，说明没有时间特异信息；先验的 +30 天平移也得 9/9（真实 0/9）。
- 压力档（15.1 / 20 bps）：bridge_z180gt1_cap_short_off post OKX +72.12% / 2.48 vs 基线 +68.62% / 2.38、Gate +72.95% vs +69.54%，调参段同样大幅落后（OKX 1.05 vs 1.35）。
- new8 未调参：bridge_z180gt1_cap_short_off post OKX +16.84% / 1.13 vs +11.63% / 0.78、Gate +30.34% / 1.65 vs +25.69% / 1.39，但 pre 段两所都更差（OKX +15.44 vs +20.84、Gate +14.61 vs +18.75）。

## 结论
**否决**。先验 / 回退均失败（先验 post 收益砍掉一半以上），最佳非先验格 post 月份不足、调参段大幅变差，且时间平移安慰剂与真实信号同样好。不改默认、不加可选策略 / 影子子账本、纸面 8788 / 8789 / 8792 不变，无代码改动。

## 勿重测（never retest by…）
不要以改 N / z 阈值 / 侧别（含 long_off、short_off、contra_both、cap_short_off）、换 relay / bridge / 二者比值（bridge 占比）、换单一国家（RU / IR / CN / TM 等）或地区加总、换 Snowflake / meek / obfs4 等传输方式、改用 Tor 中继数 / 带宽 / onion service 流量 / 洋葱地址数、改 D+N 可用滞后、换 7 / 28 日均或周频、把同一序列改成 1h 事件或仓位 / 止损缩放来重测「Tor 隐私 / 翻墙需求体制」本族；也不要换 VPN 下载量、Psiphon / Lantern 用户、OONI 审查测量等其他隐私 / 翻墙需求代理重测同一机制。

## 文件
`scratch/toruser4h/{build,mkpre,run,supp}.py`、`PRE_REGISTER.json(.sha256)`、`relay.csv`、`bridge.csv`、`run.log`、`supp.log`（研究脚本未推送）。

## 下一轮（短线）
未测 1h 事件族，开跑前必须中英文同查。本轮顺带查过：OKX / Deribit 期权 OI / 期权流、EIP-4844 blob 费、L2 sequencer 都已测，不要再选；可考虑 Tor 以外、尚无命中的官方高频公开数据源做 1h 冲击 → 8 永续篮子。
