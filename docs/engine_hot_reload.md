# 交易引擎 / 入场闸门 / 热加载自身 运行中热加载（2026-11-30 ~05:45 PST，kean t94u；基础设施，不改策略 / 默认）

## 为什么做
kean 的常设要求：策略参数和**代码**改动不用等重启就生效。此前 `qtw/hotreload.py` 只热加载 4 个模块
（strategy / adaptive / rebalance / settings），而真正决定开平、止损、定仓、闸门的 `qtw/engine.py`、各 `*_gate.py`、
`warmstart.py` 以及 `hotreload.py` 自己都要重启进程才生效。实查（2026-11-30 05:25 PST）：

| 实例 | 进程启动（PST） | engine.py 磁盘版本 | 结果 |
|---|---|---|---|
| 8788 paper-default | 2026-11-29 05:15 | 2026-11-30 01:08（含 cf068d3 停机缺口止损补扫、port_vol_cold_seed 等） | 仍跑旧 engine，**没有 sweep_gap_stops** |
| 8789 paper-cand10 | 2026-11-28 17:24 | 同上 | 同上（另缺 11-28 之后的全部 engine 改动） |
| 8792 paper-cand12 | 2026-11-28 17:24 | 同上 | 同上 |

而且三台运行中的 hotreload.py 也是旧版（没有 `stale_modules` / `restart_needed`），所以页面上连「需重启」都看不到。
参数侧没问题：新加的策略字段会从 DEFAULTS 合并进来（三台都在 2026-11-30 01:08 PST 记到了 `strategy.port_vol_cold_seed: null → false`）。
adaptive / auto_retune 不是死代码：engine 每个周期都走 `adaptive.effective_cfg`，worker 每周期调 `maybe_retune_async`，只是开关默认关。

## 改了什么
- `qtw/hotreload.py`：`RELOADABLE` 新增 `qtw.engine`、12 个闸门模块（lending / custody / cryptoeq / usd_gate / cp_gate / mof_gate /
  backstop_gate / levtok_gate / btcgold_gate / cfpb_gate / voldom_gate / volfb_gate）、`qtw.warmstart`、`qtw.hotreload`（自身）。
  按依赖顺序重载（settings → strategy → adaptive → rebalance → 闸门 → warmstart → engine → hotreload）。仍在 `engine.CYCLE_LOCK` 内换模块。
  - engine 的运行状态必须保持同一对象：`_BOOK`（纸面账本）、`_BOOK_LOCK`、`CYCLE_LOCK`、`_MARK`、`_ALIVE`（停机缺口起点）。
    重载后若任何一个被新代码重建 → **整体回退上一版**（不会出现第二个 PaperBook / 第二把周期锁）。纯缓存（`_SB_CACHE`、`_COLD_SEED_CACHE`、`_FAST_CACHE`）清空后按新代码重算。
  - 语法错误 / 执行出错 / 必需函数缺失 → 回退上一版并记错误；失败的模块在 `stale_modules` 里列出（带错误原因），`restart_needed=true`，修好文件后下一次 5 秒检查自动重载并清除。
  - 新纳入热加载范围的模块首次出现时以当前修改时间为基线，不会立刻重载。
  - `GET /api/adaptive` 的 `hot_reload` 新增 `engine_hot_reload`。环境变量 `QTW_HOT_RELOAD_ENGINE=0` 可退回只热加载原 4 个模块。
- `qtw/engine.py`：上述 5 个状态名改为 `globals().get(...) or 新建`（重载时沿用）；不改任何交易逻辑。
- 10 个闸门模块的 `_LOCK` 同样改为沿用。
- `qtw/app.py`：行情回调改为每次按名字调用 `engine.mark_from_stream`，engine 热加载后也用新函数。

仍需重启才生效：`app.py`（路由）、`paper.py` / `db.py`（账本存储）、`stream.py` / `market`（行情连接）、`*_shadow.py`（影子账线程）。

## 验证
- `tests/test_hotreload_engine.py`：在临时目录包副本 + 独立子进程里改 engine.py → 一次检查生效且账本 / 锁同一对象；语法错误回退；新代码重建 `_BOOK` 回退；修好后恢复；闸门重载保留 `_LOCK`；hotreload 自身重载保留计数与快照；`QTW_HOT_RELOAD_ENGINE=0` 关闭。全量测试 668 passed（含本文件 2 项）。
- 临时实例（/tmp 副本、独立数据目录、端口 8899、只做纸面、实盘关）：启动后改 engine.py，约 1 秒内日志「策略代码热加载 qtw.engine 成功」，账本接口照常，测完已停。

## 上线方式（一次性）
运行中的进程用的是旧 hotreload.py，它不会重载 engine，也不会重载自己 —— **每个实例需要再重启一次**（账本 / 持仓 / 止损从 SQLite 恢复，不改账本）。
重启之后，engine / 闸门 / warmstart / hotreload 自己的改动 ≤ 5 秒生效，不再需要重启。8788 / 8789 / 8792 这次重启同时会吃到 cf068d3 停机缺口止损补扫。
「风控 → 策略参数」已保存的值仍覆盖 DEFAULTS（本次没有改任何参数或默认值）。
