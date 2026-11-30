# Paper warm start (4h) — opt-in, paper-only book 8810

2026-11-29 PST. Code change: optional `strategy.paper_warm_start` (default **False**; env `QTW_PAPER_WARM_START=1`).
**No default change, no existing book touched** (8787/8788/8789/8790–8809 unchanged). New paper-only instance
`data/paper-warmstart/run.sh` → port **8810** (live orders forced off). Research basis: `docs/paper_start_policy.md`
(c_warm strong watch: #1 d8 post-2026-03 warm − cold 30d OKX +1.01 pp 7/8 months, Gate +1.30 pp 7/8; ~4× fewer
first-3-day stop-outs; reverses on untuned new8). Comparison CSV: `output/research_paper_warm_start_4h.csv` (local).

## What it does (qtw/warmstart.py, hooked at the top of engine.run_cycle)
Only once, on a brand-new book (no positions, no fills, no `paper_state.warm_start_at`):
1. Run the same-code continuous backtest (`qtw.backtest.run_backtest`, same venue official 4h spot+perp candles,
   official funding, BTC regime series, same effective params; 3000 bars) and read its state at the last closed bar.
2. For every backtest open position: `qty_paper = qty_bt × equity_paper / equity_bt`, opened at the current public
   quote (one taker fee), **stop = backtest's current stop**, `init_stop`, `tp_done`, `be_moved` copied.
   Skipped if the current quote is already past the backtest stop (the backtest would stop it next bar).
3. Backtest stop-locks still live (locked side == latest signal) → `paper_blocks` (normal `block_active` unlock).
4. Portfolio vol-target history: last 600 backtest bar-close equities × the same scale →
   `paper_state.warm_start_equity_json`; `engine.vol_scaled_cfg` prepends it to the book's own bar-close equity
   (empty for every other book → identical behaviour).
After that the book is an ordinary #1 paper book. `qtw/backtest.py` only adds `final_blocked` to its return dict.

## Found while building it
Without step 4, the first cycle immediately **added 25–30 % to every warm position** (rebalance): default
`port_vol_target = 0.3` gives the backtest k = 0.80 at 2026-11-30 04:00 UTC, but a new book has < 181 bar-close
equities so k = 1. The same holds for every cold-started book today (8788/8789: 94 bars, 8809: 6 bars → k = 1),
i.e. cold books run ~1/0.80 = 1.25× the backtest's risk/weight caps for their first 30 days. Not changed here
(default behaviour); noted as a separate reconciliation item. The first 8810 attempt (14 fills, 23:26 PST) was
discarded before the fix; the live book was re-created at 23:29 PST.

## Warm-start positions vs backtest (as of bar close 2026-11-30 04:00 UTC, OKX, default #1 d8)
Backtest equity 1909.69 (3000 bars; positions/weights identical for 1500/3000/5000 bars), vol k 0.8001; paper 8810
equity 999.77 after fees, vol k 0.8006.

| symbol | backtest (entry UTC, weight, stop dist) | paper 8810 (weight, stop dist) | cold start would do |
|---|---|---|---|
| BTC | short 10-13 08:00, 9.22 %, 41.6 % | short 8.98 %, 42.9 % | short, 2×ATR 2.7 % |
| ETH | flat, **lock −1** (ATR-stopped 10-12) | flat, lock −1 | **short**, 3.2 % |
| BNB | short 10-11 20:00, 10.59 %, 36.6 % | short 10.00 % (1 lot = 0.56 pp), 37.4 % | short, 2.5 % |
| SOL | short 10-12 00:00, 5.56 %, 58.0 % | short 5.54 %, 58.1 % | short, 3.4 % |
| XRP | short 10-10 16:00, 5.76 %, 54.1 % | short 5.77 %, 53.9 % | short, 2.9 % |
| ADA | short 10-14 20:00, 4.51 %, 67.5 % | short 4.49 %, 67.3 % | short, 3.7 % |
| DOGE | short 10-10 04:00, 5.53 %, 55.5 % | short 5.50 %, 55.1 % | short, 3.5 % |
| AVAX | short 10-14 00:00, 4.60 %, 67.6 % | short 4.57 %, 68.0 % | short, 3.6 % |
| total | 45.76 % gross, 7 shorts | 44.84 % gross, 7 shorts | 8 shorts |

All 8 symbols match (side, lock, stop price exactly, weight within one exchange lot). 7 opening fills, 0.23 U fees.

## Status / next
Paper forward test only (strong watch → paper). Compare 8810 vs 8788 (cold, same default) and vs the backtest each
report. Not a default change; any default switch needs kean's OK and ≥ 3 post months. Tests: `tests/test_warmstart.py`.
