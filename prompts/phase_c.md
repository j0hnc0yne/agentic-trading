Phase C: End-of-day journal (single pass — do not loop).

1) Use the Robinhood MCP to retrieve today's order history, final positions, and total PnL.
2) Write a structured journal entry to journal/YYYY-MM-DD.md (use today's actual date) covering: starting and ending balance, each trade taken with entry/exit prices and PnL, and an honest assessment of whether each trade followed the rules in CLAUDE.md.
3) Update memory.json: increment total_trades, recalculate win_rate, append any new mistake patterns to biggest_mistakes, append any validated setups to optimal_setups.
4) Confirm both files were written.

Stop after one iteration.
