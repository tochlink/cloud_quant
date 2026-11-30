# Paper books vs same-window backtest (2026-11-29 PST)

Research + one engine fix. **No default change, no paper book stopped / reset, live stays off.**
CSV: `output/research_paper_vs_backtest_20261129.csv` (one row per paper book + #13 / #14 shadows).
Scripts (scratch, not synced): `scratch/pvb20261129/{extract,run_book,shadow_bt,compile}.py`.

## Method
* Paper side: each book's own SQLite (read-only): `paper_ledger` equity row at ≤ 2026-11-30 04:10 UTC, `paper_fills`,
  `paper_positions`, stored `settings.config` (merged on DEFAULTS exactly like `settings.load()`).
* Backtest side: current `qtw/backtest.py` + start-policy hooks (copy, diff = hooks only), the book's exact config, OKX,
  default 8 symbols, 1000 U, real fees (perp taker 5.1 bps), official OKX 4h perp+spot candles (scratch/deep official REST
  history + data/qtw.sqlite + the paper books' own official candle cache, 0 gaps) and official OKX funding.
  Start policy = **a_cold** (what paper does): flat at the 4h bar containing the book's first ledger row, enter every in-force
  signal at that bar's open with a fresh 2×ATR stop. Window end = close of the 2026-11-30 00:00 UTC bar.
  Gate inputs are the book's own cached official CSVs.
* `bt_outage_sim`: same backtest but **no stop checks in bars when the paper books were down** (box/process stalled:
  2026-11-23 12:00 → 11-27 12:00 UTC for all books started before then; 8788 additionally 11-15 08:00 → 11-21 12:00).
* #13 / #14 shadows (1h, event): official OKX 1h perp opens, official Deribit ETH DVOL hourly; signal = registry rule
  (basket 24h log-ret ≤ −10 % and ≥ 7/8 down; #14 ∪ DVOL z168 ≥ 3); entry next-bar open, exit open H = 24 / 48 bars later;
  first trade uses the paper notionals, fees 5.1 bps per leg, funding ignored.

## Result (U on 1000 U; paper − backtest = diff)

| port | book | paper | backtest | diff | outage-sim bt | paper − outage-sim | gate − 8788 paper | gate − ctrl bt |
|---|---|---|---|---|---|---|---|---|
| 8788 | #1 control | +58.68 | +42.46 | +16.22 | +57.65 | +1.03 | — | — |
| 8789 | #10 | +55.49 | +31.61 | +23.88 | +51.90 | +3.59 | −3.73 | −10.86 |
| 8792 | #10+#12 | +54.20 | +31.61 | +22.59 | +51.90 | +2.30 | −5.02 | −10.86 |
| 8793 | lending gate | −14.11 | −64.89 | +50.78 | −16.13 | +2.02 | −6.05 | 0.00 |
| 8794 | custody gate | −17.37 | −64.70 | +47.33 | −10.80 | −6.57 | −5.25 | 0.00 |
| 8795 | crypto-equity gate | −9.38 | −61.25 | +51.88 | −6.36 | −3.02 | −8.30 | 0.00 |
| 8796 | USD gate | −9.18 | −61.82 | +52.64 | −7.75 | −1.43 | −6.59 | 0.00 |
| 8797 | #1 (+#16 shadow) | −10.23 | −61.82 | +51.59 | −7.75 | −2.48 | −4.19 | 0.00 |
| 8798 | MOF gate | +3.72 | −53.04 | +56.76 | −9.63 | +13.35 | −2.27 | 0.00 |
| 8799 | backstop gate | +4.18 | +4.14 | +0.03 | | | +1.06 | 0.00 |
| 8800 | CP-spread gate | −2.56 | +4.30 | −6.86 | | | −2.06 | 0.00 |
| 8801 | #1 (+#18 shadow) | +1.26 | +1.23 | +0.02 | | | −0.70 | 0.00 |
| 8802 | lev-token gate | +5.86 | +1.23 | +4.63 | | | +0.78 | 0.00 |
| 8803 | vol-dominance gate | −14.19 | −10.82 | −3.37 | | | −2.03 | 0.00 |
| 8804 | vol-feedback gate | −14.78 | −12.89 | −1.90 | | | −2.82 | 0.00 |
| 8805 | 3-gate vote | −12.90 | −12.89 | −0.01 | | | −1.62 | 0.00 |
| 8806 | macro 6-gate vote | −12.62 | −15.71 | +3.10 | | | −0.18 | 0.00 |
| 8807 | BTC-gold gate | −20.88 | −19.43 | −1.44 | | | −4.96 | 0.00 |
| 8808 | CFPB gate | −16.92 | −19.43 | +2.51 | | | −2.20 | 0.00 |
| 8809 | M21_C | −33.81 | −16.25 | −17.56 | | | −4.62 | +0.32 |
| 8788 | #13 shadow | −28.63 | +37.46 | −66.09 | | | | |
| 8788 | #14 shadow | −17.00 | +53.24 | −70.25 | | | | |

## Causes
1. **Downtime stop gap (engine bug, fixed).** All books were stalled 2026-11-23 13:57 → 11-27 14:48 UTC (no restart in the
   log, ledger gap of about 4 days). In the 11-23 14:00 UTC hour every coin spiked through the shorts' ATR stops (BTC high 64570
   vs stop 64204; official OKX 1h). The backtest stops out and locks re-entry. Paper came back with prices lower again, checked
   stops only against the *current* mark, and kept the positions. Once the backtest skips stops during the outage
   (`bt_outage_sim`) it reproduces paper within −6.6 … +3.6 U for 8788–8797. That explains the +45 … +57 U gaps.
   Paper was lucky here, but its state (positions / locks) diverged from the backtest.
   **Fix**: `qtw/engine.py` `sweep_gap_stops` / `gap_stop_hits`. When the book has been inactive for more than 15 min (in-memory last-alive
   time, starting from the last persisted mark at load; WS marks after resume don't hide the gap), official closed 1h
   candles that overlap the gap are checked against each position's stop. If the stop was crossed, the position is closed at the
   **current real price** (no back-dated fill at the stop price, same rule as the shadow "到期补平"). The reason stays
   ATR止损 / 保本止损, so the re-entry lock matches the backtest. The event names the bar, the extreme and the stop. If candles
   can't be fetched, the sweep fails open. Called from `poll_stops` and `run_cycle`. Replayed on the real 11-23 → 11-27
   gap for 8797, all 8 positions are flagged (7 at the 14:00 bar, XRP / SOL at 13:00). Tests: `tests/test_gap_stop_sweep.py`
   (8). Full suite passes. engine.py is not hot-reloadable, so running books pick it up on their next restart. Restarts are
   exactly when it matters, and current marks are fresh, so there's no retroactive close.
2. **Cold start mid-bar (not a bug; start-policy study docs 4def5015).** Paper enters at the mark when the book starts
   (e.g. 8809 at 09:53 UTC, 1h53m after the 08:00 bar open, about 1.3 % lower), so its stop sits about 1.3 % closer. 8809 lost
   7 of 8 shorts to stops vs 1 in the backtest (−33.81 vs −16.25). The same mechanism explains 8800 (−6.9), 8802 (+4.6), 8798 (+13 after outage).
3. **#13 / #14 shadows: outage, not the strategy.** The first event (trigger 11-14 20:00 / 21:00 UTC) should have exited
   11-15 21:00 / 11-16 22:00. 8788 was stalled 11-15 08:59 → 11-21 15:03, and the overdue exit only happened 11-22 06:00 /
   06:52 UTC (#13 on pre-fix code, #14 "晚 127 根"). The second event (11-21 04:00 / 05:00 UTC, backtest +27 / +40 U) fell in
   the outage and was correctly not entered late (stale_skip). Backtest over the same window: #13 +37.46, #14 +53.24.
4. **Gates have not acted yet.** In every gate book's window the backtest equals the default control (gate − ctrl bt = 0.00).
   No gate blocked or allowed anything different, because all entries were the in-force shorts at start. Paper gate − 8788 (−8.3 … +1.1 U) is
   purely start timing (fresh book vs 8788's older, wider stops), not gate value. M21_C sizing: +0.32 U vs control.

## Verdict
* #13 / #14: **alive** (backtest same window +3.7 % / +5.3 %; paper losses are outage artifacts). Keep shadowing.
* #10 / #10+#12: weak so far (−10.9 U vs #1 in backtest over 15 days; paper −3.7 / −5.0). Too short to judge.
* All gate books (8793–8808) and M21_C: **no information yet**. Gates had zero decisions in-window. None broken.
  None stopped.
* Box / process stalls (4–6 days) dominate every paper P&L so far. Paper-vs-backtest checks should exclude outage windows.
