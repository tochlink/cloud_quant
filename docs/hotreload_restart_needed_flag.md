# 不可热加载代码的“需重启”标记（2026-11-29 ~22:15 PST，运维改进，不改策略 / 默认）

## 为什么
热加载（`qtw/hotreload.py`）只覆盖 `qtw.strategy / adaptive / rebalance / settings`。`engine.py`、各 `*_shadow.py`、闸门模块、`app.py` 改了以后，
运行中的实例仍跑旧代码，但 `/api/health` 看不出来。本轮实查（`output/research_paper_code_staleness_20261129.csv`）：
- 8788（启动 2026-11-29 04:25 PST）、8789 / 8792（启动 2026-11-28 16:33 PST）都早于 `engine.py` 的跳空止损补扫修复（cf068d3，文件 2026-11-29 21:30 PST），
  所以三个纸面实例**都还没有** `sweep_gap_stops`。11-23→11-27 的 4 天停摆是进程冻结后继续跑（日志里没有重启），
  旧代码在下一次冻结恢复后仍只按当前价判止损，和回测会再次分叉。
- 8789 / 8792 另有 shadow / strategies / downtime / backtest / 闸门等 14 个不可热加载文件比进程新（磁盘内容是否真的变了无法从 mtime 判断）。

## 改动
- `hotreload.snapshot_boot()`（`start()` 时调用）记录本进程已加载的全部 `qtw.*` 模块文件修改时间；之后懒加载的模块首次出现时记为基准。
- `hotreload.stale_modules()`：磁盘修改时间晚于基准、且不在 `RELOADABLE` 里的模块 → `{"module","file","changed_at"}`；每个模块只记一次 WARNING 日志。
  只读：不重载、不重启、不碰账本 / 持仓 / 止损。
- `/api/health` 新增 `code_restart_needed`（bool）和 `stale_modules`（模块名列表）；`/api/adaptive` 的 `hot_reload` 段新增 `restart_needed` 与明细。
- 测试：`tests/test_hotreload_stale.py`（2）、`tests/test_health.py` 增加字段断言。全量 655 passed。

## 生效
新字段本身也在 `app.py` / `hotreload.py` 里，要等实例下次重启才出现。重启会从 SQLite 恢复账本、持仓、止损与再入场锁（不是冷启动），
同时装上 cf068d3 的跳空止损补扫。本轮没有重启 8788 / 8789 / 8792（健康，按规则只在宕机时重启），建议 kean 决定是否手动重启：
`data/<dir>/run.sh` 的健康检查是幂等的，要先停旧进程再运行。
