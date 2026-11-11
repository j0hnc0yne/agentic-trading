Phase B: Execution scan (single pass — do NOT loop. Cron re-invokes this every 15 minutes, so run exactly one iteration and exit).

1) Read memory.json for failure patterns.
2) Run `.venv/bin/python scripts/market_scanner.py` and parse signals.
3) Use the Robinhood MCP to check current positions and buying power.
4) For each new signal: verify R:R is at least 1:2, confirm the ticker has NOT already run >10% intraday (no FOMO), and confirm it does not match a failure pattern in memory.json.
5) If all criteria pass, place a LIMIT buy order (never a market order) sized at max 15% of buying power for a day trade. Immediately follow every fill with a GTC stop-loss order. Every buy must be paired with a stop.
6) Time-based rules (times are Central; the Pi's clock is set to America/Chicago):
   - If it is 2:30 PM CT or later, do NOT open any new positions.
   - If it is 2:45 PM CT or later, close ALL open intraday positions using marketable limit orders. Everything must be flat by 2:55 PM CT.
7) Report every action taken or skipped, and why.

Do not loop or sleep. Complete one pass and exit.
