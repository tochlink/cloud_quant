# 短线新族：OKX 官方公开带单（copy-trading）带单员平仓流 → 8 币永续 1h 事件（2026-11-29 ~00:22–01:10 PST，研究；否决 / 继续实时记录）

## 查重
rg `copytrading / 带单 / 跟单 / lead_trader` 于 docs/STRATEGY_FORMULAS.md、docs/*.md、`output/research_*.csv`、scratch、app：0 命中。新数据源、新机制。

## 数据源（官方公开、无密钥）
- `GET https://www.okx.com/api/v5/copytrading/public-lead-traders?instType=SWAP&page=N`（排行榜，2026-11-29 dataVer 20261129150001：18 页 / 175 名带单员）
- `GET .../public-current-subpositions?instType=SWAP&uniqueCode=X`（当前持仓）
- `GET .../public-subpositions-history?instType=SWAP&uniqueCode=X&limit=100&after=<subPosId>`（已平仓位，官方只保留约 3 个月：最早 openTime / closeTime 均为 2026-08-28 16:00 UTC 附近）
- 价格：OKX / Gate 官方 1h USDT 永续 d8（BTC ETH BNB SOL XRP ADA DOGE AVAX），共享 pickle 到 2026-11-27 19:00 UTC，之后由官方 K 线接口补到 2026-11-29 07:00 UTC（只收已收盘 K 线）；OKX / Gate 官方资金费。无模拟、无回补、无现货替代。

## 实时记录器（短历史官方序列必须现在开始实录）
`scratch/copytrade/record.py`（`run.sh` 幂等重启，nohup + `record.pid` + `record.log`）每 15 分钟抓全部排行榜带单员排名字段 + 当前持仓，写入本地 SQLite `data/copytrade.sqlite`（表 snapshots / ranks / positions；不入库、不推送）。首个快照 2026-11-29 00:23:47 PST：175 名带单员、1,912 个当前持仓。遇到官方 59269（该带单员不存在 / 非合约带单）跳过。

## 回补（只用官方历史）
- 175 名在榜带单员全部翻页 → 96 名有历史，原始 71,941 行（`scratch/copytrade/subpos_history_raw.csv`，64 行官方无 closeTime 已剔除）。d8 币平仓 36,779 笔、92 名带单员（ETH 15,096、BTC 7,949、SOL 5,046、DOGE 3,880、XRP 3,272、ADA 1,477、BNB 57、AVAX 41）。
- 名义金额 N = margin × lever（USDT）。

## 前视与幸存者偏差（必须注意）
- 历史接口只返回**已平仓**仓位。一个仓位在 openTime 时是否可见，只有实时 current-subpositions 才知道；因此回测只用 **closeTime 时可知**的信息：平仓事件本身（以及该仓位的开仓信息，按 closeTime 才使用）。开仓流信号只能靠今天起的实时记录器前向积累。
- 只有当前在榜的带单员（被淘汰 / 下榜者缺失）→ 幸存者偏差，历史 pnl 类信号偏乐观。
- 官方保留期约 3 个月，起点按开仓时间截断：2026-08-28 前开、之后平的仓位缺失。z 的 168h 基线在 2026-09-05 前混有零值（预注册窗口从 09-01 开始；下面给出去掉暖机期的事后敏感性，仅供参考）。

## 公式（`scratch/copytrade/PRE_REGISTER.json`，sha256 `de3441d42b01563d662c63539859b53b5c6eabc7036d0d67ad123cc0fe3eb888`，2026-11-29 00:25:37 PST 在任何 PnL 前锁定 48 格）
- 小时 i、币 j：`netN = Σ s·N`（s=+1 多 / −1 空，按 closeTime 落入小时 i 的平仓；>0 = 净平多名义）；`spnl = Σ s·pnl`（>0 = 多单实现盈利 / 空单实现亏损）。
- `X = Σ_{L 根} x`，L ∈ {1, 4}；`z = (X − mean_168) / std_168`（前 168 根，≥120，std>0）；|z| ≥ k，k ∈ {3, 5}；q = sign(z)；同币不重叠。
- 方向：netN follow d = −q（跟随平仓流：平多 = 卖 → 做空），fade d = +q；spnl follow d = +q（动量），fade d = −q。
- 交易：单币，第 i+1 根开盘吃单入场，持有 H ∈ {12, 24, 48} 根后开盘离场，计官方资金费；实费 5.1 bps/边，压力 15.1 bps/边，maker 2 bps 只作敏感性。
- 先验 `netN_L4_k3_follow_H24`；回退 `spnl_L4_k3_fade_H24`。
- 6 槽：OKX 全窗 / 前半 / 后半、Gate 全窗 / 前半 / 后半（中点 2026-10-15 15:30 UTC）。可用 = 6/6 实费均值 > 0；有希望 = 可用 + 两所 t>1.5 + 随机分位 ≥90 + 一步邻域过半为正；即使有希望也最多「前向观察 / 影子纸面」，绝不改默认。
- 基线：同脚本无条件全多 / 全空；随机时点安慰剂 200 次（同笔数、随机小时 / 币 / 方向）；±168 / +336h 平移。

## 结果（`output/research_okx_copytrade_leadtrader_event_1h.csv`，1,084 行；每笔实费净 bps；事件入场 2026-09-01 03:00 → 2026-11-28 08:00 UTC）
- **先验 netN_L4_k3_follow_H24 4/6 → 否决**：OKX 全窗 +19.6（124 笔，t 0.67，中位 +8.2），前半 −24.0、后半 +67.7；Gate +19.5（t 0.66）/ −24.3 / +67.7；压力费 OKX −0.4、Gate −0.5；随机分位 OKX 90、Gate 82；平移 −168 / +168 / +336h 为 −17.9 / −13.3 / −25.8；邻域 k5 −5.6、L1 −2.9、H12 −5.3、H48 −3.4（全负）；去掉 09-05 前暖机 11 笔后 OKX +6.1（t 0.20）。做空腿 78 笔均值 +6.6，做多腿 46 笔 +41.7。
- **回退 spnl_L4_k3_fade_H24 4/6 → 不可用**：OKX +42.5（120 笔，t 1.41，中位 +55.1），前半 −7.4、后半 +101.5；Gate +42.6（t 1.41）/ −7.3 / +101.5；压力费 +22.5 / +22.6；随机分位 OKX 95、Gate 97；平移 −168 / +168 / +336h 为 −54.5 / −67.2 / −88.4（真信号击败平移）；邻域 k5 +22.9（4/6）、L1 +26.1（4/6）、H48 +23.1（4/6）、H12 −0.8（2/6）；去掉暖机 10 笔后 OKX +39.2（t 1.28）。做多腿 72 笔 +55.6、做空腿 48 笔 +22.9（同窗全多基线为负，不是单纯吃市场 β）。
- 48 格中 6/6 可用：**0 格**；最好 4/6（均为前半或后半一段为负）。
- 同脚本无条件基线（OKX 实费）：全多 H12 / H24 / H48 = −26.1 / −41.3 / −71.1；全空 = +5.7 / +20.9 / +50.7（样本期 3 个月单边下跌）。
- OKX 与 Gate 是同一批币的两份官方价格，结果几乎一致，不能视为两份独立证据。

## 结论
**否决（只保留实时记录作前向观察）**。先验 4/6、t 0.67、压力费为负、邻域全负；回退 4/6、t 1.41 < 1.5、前半为负，未达预注册「有希望」门槛。历史只有约 3 个月、无 deep / test / post 分段，本族最多只能「前向观察」，不改默认、不加影子、无代码 / 纸面改动。
- 前向复核（只用记录器数据，2027-02 后）：回退 `spnl_L4_k3_fade_H24` 在实录的 closeTime 序列上新增 ≥60 笔、两所实费均值 > +30 bps 且 t > 1.5，才可申请影子纸面；开仓流（current-subpositions 新增仓位）信号须先单独预注册。

## 勿重测（never retest by…）
不要用改 L / k / H / z 窗口 / follow↔fade、netN↔spnl↔笔数 / 名义 / 杠杆 / 胜率、按 AUM / 排名 / 跟单人数加权或筛选带单员、换币池、改 15m / 4h 的方式在同一份 3 个月历史上重测本族；只能用 `data/copytrade.sqlite` 前向实录数据复核。

## 文件
- 结果 `output/research_okx_copytrade_leadtrader_event_1h.csv`（不入库）；记录器 `scratch/copytrade/{okxapi,record}.py`、`run.sh`；回补 `backfill.py`、`subpos_history_raw.csv`、`ranks_at_backfill.csv`；研究 `prereg.py`、`run.py`、`analyze.py`、`PRE_REGISTER.json(.sha256)`、`hourly_series.csv`、`events_all.csv`、`grid_raw.csv`；价格补齐 `ext_px.py`、`px/`。

## 下一轮（长线）
新机制官方数据源 4h 默认书入场闸门（执行者先查重后选题）。
