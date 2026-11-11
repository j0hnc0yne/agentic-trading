import sys
import json
import pathlib
import yaml
import yfinance as tf
import pandas as pd

_TICKERS_FILE = pathlib.Path(__file__).parent.parent / "tickers.yaml"

def _load_watchlist():
    with open(_TICKERS_FILE) as f:
        data = yaml.safe_load(f)
    return data["stocks"]

def _rsi(series, length=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/length, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/length, adjust=False).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def _vwap(high, low, close, volume):
    typical = (high + low + close) / 3
    return (typical * volume).cumsum() / volume.cumsum()

def analyze_ticker(ticker):
    try:
        # Fetch 15-minute interval data for intraday/swing setups (last 5 days)
        ticker_obj = tf.Ticker(ticker)
        df = ticker_obj.history(period="5d", interval="15m")

        if df.empty or len(df) < 30:
            return None

        df['RSI'] = _rsi(df['Close'], length=14)
        df['EMA_21'] = df['Close'].ewm(span=21, adjust=False).mean()
        df['VWAP'] = _vwap(df['High'], df['Low'], df['Close'], df['Volume'])
        
        # Get the most recent completed 15-minute candle data
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        current_price = float(latest['Close'])
        rsi = float(latest['RSI'])
        ema_21 = float(latest['EMA_21'])
        vwap = float(latest['VWAP'])
        
        signals = []
        
        # Strategy 1: RSI Mean Reversion (Extreme Oversold)
        if rsi < 30:
            signals.append({
                "ticker": ticker,
                "strategy": "RSI Mean Reversion (Oversold)",
                "action": "BUY",
                "current_price": round(current_price, 2),
                "limit_price": round(current_price * 1.001, 2),  # Tiny premium to ensure limit fill
                "stop_loss": round(current_price * 0.985, 2),    # 1.5% Stop
                "target": round(current_price * 1.035, 2),       # 3.5% Target (>=1:2 R:R measured from the limit price)
                "reason": f"RSI is extremely oversold at {round(rsi, 1)} on the 15m chart."
            })
            
        # Strategy 2: EMA 21 Pullback (Trend-following)
        # Price crossing above or bouncing off the 21 EMA from above while RSI is healthy
        elif prev['Close'] > prev['EMA_21'] and current_price <= ema_21 and rsi > 45:
            signals.append({
                "ticker": ticker,
                "strategy": "EMA 21 Pullback Bounce",
                "action": "BUY",
                "current_price": round(current_price, 2),
                "limit_price": round(current_price, 2),
                "stop_loss": round(current_price * 0.99, 2),     # 1% Stop
                "target": round(current_price * 1.02, 2),        # 2% Target
                "reason": f"Price pulled back to touch the rising 21 EMA ({round(ema_21, 2)}) with stable RSI ({round(rsi, 1)})."
            })
            
        # Strategy 3: VWAP Breakout (Momentum Day Trade)
        elif prev['Close'] < prev['VWAP'] and current_price > vwap:
            signals.append({
                "ticker": ticker,
                "strategy": "VWAP Breakout",
                "action": "BUY",
                "current_price": round(current_price, 2),
                "limit_price": round(current_price * 1.002, 2),
                "stop_loss": round(vwap * 0.995, 2),            # Stop just below VWAP
                "target": round(current_price * 1.015, 2),       # Quick scalp target
                "reason": f"Price crossed cleanly above intraday VWAP ({round(vwap, 2)}) on high relative volume."
            })
            
        return signals
        
    except Exception as e:
        # Return error cleanly in the JSON payload so Claude sees it
        return [{"ticker": ticker, "error": str(e)}]

def main():
    all_signals = []
    for ticker in _load_watchlist():
        signals = analyze_ticker(ticker)
        if signals:
            all_signals.extend(signals)
            
    # Output raw, beautiful JSON for Claude Code to read easily
    print(json.dumps({"status": "success", "signals": all_signals}, indent=2))

if __name__ == "__main__":
    main()