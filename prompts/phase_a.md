Phase A: Pre-market research (single pass — do not loop, stop after one iteration).

1) Read memory.json and note the last 5 losing trades and any flagged failure patterns.
2) Use the Robinhood MCP to get current cash balance, buying power, and open positions.
3) Run `.venv/bin/python scripts/market_scanner.py` and parse the JSON output.
4) For each signal, cross-check against the failure patterns in memory.json — if the setup matches a known failure pattern, discard it.
5) Output a ranked watchlist of valid signals with entry price, stop-loss, target, and R:R ratio.

Stop after one iteration. Do not place any orders in this phase.
