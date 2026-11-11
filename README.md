


```bash
/loop "Run the market scanner script, execute any high-conviction trades that match our CLAUDE.md criteria via the Robinhood MCP, log the results, and then pause for 5 minutes before checking again. Limit this execution loop to 20 total iterations."
```


Phase A — run once at 8:15 AM CT

```
Phase A: Pre-market research. 1) Read memory.json and note the last 5 losing trades and any flagged failure patterns. 2) Use the Robinhood MCP to get current cash balance, buying power, and open positions. 3) Run `.venv/bin/python scripts/market_scanner.py` and parse the JSON output. 4) For each signal, cross-check against the failure patterns in memory.json — if the setup matches a known failure pattern, discard it. 5) Output a ranked watchlist of valid signals with entry price, stop-loss, target, and R:R ratio. Stop after one iteration.
```

---
Phase B — start at 08:30 AM CT, runs every 15 min

```
/loop 15m max 26 iterations Phase B: Execution scan. 1) Read memory.json for failure patterns. 2) Run `.venv/bin/python scripts/market_scanner.py` and parse signals. 3) Use Robinhood MCP to check current positions and buying power. 4) For each new signal: verify R:R is at least 1:2, confirm the ticker has NOT already run >10% intraday (no FOMO), confirm it does not match a failure pattern in memory.json. 5) If all criteria pass, place a limit buy order sized at max 15% of buying power for day trades. Immediately follow every fill with a GTC stop-loss order. 6) If it is 2:30 PM CT or later, do not open any new positions. If it is 2:45 PM CT or later, close all open intraday positions with limit orders so everything is flat by 2:55 PM CT. 7) Report all actions taken or skipped and why.
```

---
Phase C — run once at 3:15 PM CT

```
Phase C: End-of-day journal. 1) Use Robinhood MCP to retrieve today's order history, final positions, and total PnL. 2) Write a structured journal entry to journal/YYYY-MM-DD.md (use today's actual date) covering: starting and ending balance, each trade taken with entry/exit prices and PnL, and an honest assessment of whether each trade followed the rules in CLAUDE.md. 3) Update memory.json: increment total_trades, recalculate win_rate, append any new mistake patterns to biggest_mistakes, append any validated setups to optimal_setups. 4) Confirm both files were written.
```