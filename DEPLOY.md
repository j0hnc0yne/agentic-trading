# Headless deployment — Raspberry Pi (cron-driven)

Run the autonomous trading agent unattended on an always-on Raspberry Pi, so no
laptop needs to stay open. The "agent" is Claude Code itself reading `CLAUDE.md`;
cron fires discrete non-interactive `claude -p` runs at the CT phase times, and
each run rebuilds context from `CLAUDE.md` + `memory.json` + `journal/` + live
Robinhood positions. There is **no** long-lived `/loop` process — cron supplies
the 15-minute Phase B cadence.

## 1. Prepare the Pi

- Raspberry Pi 4/5 (2 GB+), 64-bit Raspberry Pi OS. Confirm ARM64: `uname -m` → `aarch64`.
- Set the clock to Central so cron times are literal and journal dates match (DST is automatic):
  ```
  sudo timedatectl set-timezone America/Chicago
  ```
- Install Node LTS + Claude Code:
  ```
  curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
  sudo apt install -y nodejs
  npm install -g @anthropic-ai/claude-code
  claude --version
  ```
- Install Python tooling:
  ```
  sudo apt install -y python3 python3-venv python3-pip build-essential
  ```

## 2. Get the repo + state onto the Pi

- Clone or `rsync` this repo to `~/git/webull`.
- Carry over the git-ignored state files. On the Mac, bundle them and copy the
  tarball to the Pi (`r.tar` is git-ignored):
  ```
  cd ~/git/webull
  tar cf r.tar tickers.yaml memory.json journal/
  scp r.tar pi@<pi-host>:~/git/webull/
  ```
  Then on the Pi:
  ```
  cd ~/git/webull
  tar xf r.tar
  ```
  (For a fresh start without the Mac state: `cp tickers.yaml.example tickers.yaml`.)
  Also copy `.claude/settings.local.json` from your Mac if it isn't present.
- Rebuild the venv on ARM (the committed `.venv` is macOS/Homebrew-locked and will not run here):
  ```
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
  ```
  If `pandas`/`numpy` are slow to build, use piwheels or the apt packages:
  ```
  .venv/bin/pip install --extra-index-url https://www.piwheels.org/simple -r requirements.txt
  # or fallback: sudo apt install -y python3-pandas python3-numpy
  ```
- Smoke-test the scanner (no trading, no auth needed — Yahoo Finance only):
  ```
  .venv/bin/python scripts/market_scanner.py
  ```
- Make the runner executable:
  ```
  chmod +x scripts/run_phase.sh
  ```

## 3. One-time authentication (needs a browser once, over SSH)

**Claude subscription token (headless-friendly):**
```
claude setup-token
```
It prints a URL — open it on your laptop, approve, paste the code back. Save the
resulting token for the crontab (`CLAUDE_CODE_OAUTH_TOKEN`). If `setup-token`
isn't available on the installed version, run `claude` once interactively over
SSH to log in; the credential persists in `~/.claude`.

**Robinhood MCP (remote OAuth HTTP server — nothing to install):**
```
cd ~/git/webull
claude mcp add --transport http robinhood-trading https://agent.robinhood.com/mcp/trading
claude    # start once interactively; approve the MCP OAuth URL in your laptop browser
```

**Verify both:**
```
cd ~/git/webull
claude -p "list my open equity positions using the robinhood tools" --dangerously-skip-permissions
```
Should return live account data.

## 4. cron schedule

`crontab -e` (Pi is already in America/Chicago, so these fire at true CT):
```
CLAUDE_CODE_OAUTH_TOKEN=<token from step 3>
PATH=/usr/bin:/usr/local/bin:/usr/lib/node_modules/.bin
# Optional: cheaper model for the frequent Phase B runs
# CLAUDE_MODEL=claude-sonnet-5-5

# Phase A — watchlist, once at 08:15 CT, weekdays
15 8 * * 1-5   /home/pi/git/webull/scripts/run_phase.sh a

# Phase B — execution, every 15 min from 08:30 through 14:45 CT, weekdays.
# The prompt itself stops new entries at 2:30 CT and flattens at 2:45 CT.
30,45 8 * * 1-5    /home/pi/git/webull/scripts/run_phase.sh b
*/15 9-14 * * 1-5  /home/pi/git/webull/scripts/run_phase.sh b

# Phase C — journal + memory update, once at 15:15 CT, weekdays
15 15 * * 1-5  /home/pi/git/webull/scripts/run_phase.sh c
```
(Adjust `/home/pi/...` to the real repo path. If you set `CLAUDE_MODEL` for all
runs but want Opus for A/C, split it into per-line env instead.)

## 5. Operate

- Every run logs to `logs/phase_<x>_<timestamp>.log`. Add a nightly prune / logrotate so the SD card doesn't fill.
- **Kill switch:** `touch ~/git/webull/HALT` halts all trading (each run exits early); `rm HALT` resumes. No crontab edit needed.
- cron survives reboots automatically.

## 6. Verify end-to-end (first day, watched)

1. `.venv/bin/python scripts/market_scanner.py` emits JSON (toolchain OK).
2. The `claude -p "list my open equity positions ..."` check returns live data (auth + MCP OK).
3. During market hours, run `scripts/run_phase.sh a`, then `b`, then `c` by hand and watch `logs/`. Confirm any orders are LIMIT orders each paired with a GTC stop, and that `memory.json` / `journal/` update after `c`.
4. Next morning, confirm cron fired unattended: check `logs/` timestamps and `grep CRON /var/log/syslog`.
5. Test the kill switch: `touch HALT`, run `scripts/run_phase.sh b`, confirm it skips; `rm HALT`.

## Known caveats

- **OAuth expiry is the top operational risk.** The Robinhood MCP token (and possibly the Claude token) can expire; unattended runs then fail silently until you re-auth in a browser. Watch `logs/` for auth errors early on.
- Fully autonomous live trading with `--dangerously-skip-permissions` has no external circuit breaker beyond the rules in `CLAUDE.md` and the `HALT` file. That is the intended posture; `HALT` is your manual stop.
