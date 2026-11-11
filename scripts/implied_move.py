import argparse
import datetime
import pandas as pd
import yfinance as yf


def get_implied_move(ticker_symbol):
    # 1. Fetch the stock data
    ticker = yf.Ticker(ticker_symbol)

    # Get the current/last closing price of the stock
    todays_data = ticker.history(period="1d")
    if todays_data.empty:
        print(f"Could not find stock data for {ticker_symbol}")
        return
    current_price = todays_data["Close"].iloc[-1]

    # 2. Get all available options expiration dates
    expirations = ticker.options
    if not expirations:
        print(f"No options chain found for {ticker_symbol}")
        return

    # 3. Pick the expiration that actually covers the next earnings date. The
    # nearest expiration alone isn't safe here: if earnings fall after it
    # (e.g. a weekly option expires before the earnings date), that chain's
    # implied move says nothing about the earnings reaction.
    target_expiration = expirations[0]
    earnings_date = None
    try:
        calendar = ticker.calendar
        earnings_dates = calendar.get("Earnings Date") if calendar else None
        if earnings_dates:
            earnings_date = earnings_dates[0]
    except Exception:
        earnings_date = None

    if earnings_date:
        covering = [
            exp for exp in expirations
            if datetime.date.fromisoformat(exp) >= earnings_date
        ]
        if covering:
            target_expiration = covering[0]

    print(f"Stock: {ticker_symbol.upper()}")
    print(f"Current Price: ${current_price:.2f}")
    if earnings_date:
        print(f"Next Earnings Date: {earnings_date}")
    print(f"Analyzing Options Expiration: {target_expiration}\n")

    # 4. Fetch the options chain for that target date
    opt_chain = ticker.option_chain(target_expiration)
    calls = opt_chain.calls
    puts = opt_chain.puts

    # 5. Find the closest At-The-Money (ATM) strike price, restricted to
    # strikes present in both chains so the later put lookup can't miss
    common_strikes = set(calls["strike"]) & set(puts["strike"])
    if not common_strikes:
        print(f"No overlapping call/put strikes found for {ticker_symbol}")
        return
    calls = calls[calls["strike"].isin(common_strikes)].copy()
    calls["diff"] = (calls["strike"] - current_price).abs()
    atm_strike = calls.loc[calls["diff"].idxmin()]["strike"]

    # 6. Extract the Call and Put prices for the ATM strike
    # We use the 'lastPrice' or the midpoint of the 'bid' and 'ask' for accuracy
    atm_call_row = calls[calls["strike"] == atm_strike].iloc[0]
    atm_put_row = puts[puts["strike"] == atm_strike].iloc[0]

    # Using midpoint (Bid/Ask average) is more accurate than 'lastPrice' when markets are closed
    call_price = (atm_call_row["bid"] + atm_call_row["ask"]) / 2
    put_price = (atm_put_row["bid"] + atm_put_row["ask"]) / 2

    # Fallback to lastPrice if bid/ask is zero or missing (e.g., illiquid options)
    if pd.isna(call_price) or call_price == 0:
        call_price = atm_call_row["lastPrice"]
    if pd.isna(put_price) or put_price == 0:
        put_price = atm_put_row["lastPrice"]

    # 7. Calculate the Implied Move
    implied_move_dollar = call_price + put_price
    implied_move_percent = (implied_move_dollar / current_price) * 100

    # 8. Print the Results
    print(f"--- Results (ATM Strike: ${atm_strike:.2f}) ---")
    print(f"ATM Call Midpoint Price: ${call_price:.2f}")
    print(f"ATM Put Midpoint Price:  ${put_price:.2f}")
    print(f"Estimated Implied Move:  ±${implied_move_dollar:.2f}")
    print(f"Percentage Implied Move: ±{implied_move_percent:.2f}%")
    print(
        f"Expected Range:          ${(current_price - implied_move_dollar):.2f} to ${(current_price + implied_move_dollar):.2f}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Calculate the options-implied move for a stock's next earnings-covering expiration."
    )
    parser.add_argument("ticker", help="Ticker symbol to analyze, e.g. AAPL")
    args = parser.parse_args()
    get_implied_move(args.ticker)
