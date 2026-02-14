import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import requests
import zipfile
import io

# -----------------------------
# CONFIG
# -----------------------------
MIN_1M_RETURN = 20      # % (you can change)
EMA_PERIOD = 20
RECENT_HIGH_DAYS = 20

NSE_UNIVERSE = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY",
    "ITC", "LT", "AXISBANK", "KOTAKBANK",
    "BHARTIARTL", "SUNPHARMA", "HINDUNILVR",
    "ASIANPAINT", "TITAN", "ULTRACEMCO",
    "BAJFINANCE", "MARUTI", "SBIN"
]


def load_nifty500_symbols(csv_path="ind_nifty500list.csv"):
    """
    Loads NSE symbols from NIFTY 500 CSV file.
    Expects columns: Symbol, Series
    """
    df = pd.read_csv(csv_path)

    # Keep only equity series
    df = df[df["Series"] == "EQ"]

    symbols = (
        df["Symbol"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
        .tolist()
    )

    print(f"✅ Loaded {len(symbols)} NSE stocks from {csv_path}")
    return symbols

# -----------------------------
def scan_stock(symbol):
    df = yf.download(
        symbol + ".NS",
        period="4mo",
        interval="1d",
        progress=False
    )

    if df.empty or len(df) < 30:
        return None

    close = df["Close"]
    high = df["High"]

    # --- 1 month return (21 trading days)
    one_month_return = (
        (close.iloc[-1].item() / close.iloc[-21].item()) - 1
    ) * 100

    # --- EMA (force scalar)
    ema20 = close.ewm(span=EMA_PERIOD, adjust=False).mean().iloc[-1].item()

    # --- Recent high (exclude today, force scalar)
    recent_high = high.rolling(RECENT_HIGH_DAYS).max().iloc[-2].item()

    # --- Qualification
    if (
        one_month_return < MIN_1M_RETURN
        or close.iloc[-1].item() <= ema20
    ):
        return None

    entry_ready = close.iloc[-1].item() > recent_high

    return {
        "Symbol": symbol,
        "1M_Return_%": round(one_month_return, 2),
        "Close": round(close.iloc[-1].item(), 2),
        "20D_High": round(recent_high, 2),
        "Above_20EMA": close.iloc[-1].item() > ema20,
        "ENTRY_READY": "YES" if entry_ready else "NO"
    }

# -----------------------------
def main():
    print("\n📈 NSE MOMENTUM SCANNER")
    print(f"Criteria: 1M Return ≥ {MIN_1M_RETURN}% | Above 20 EMA\n")

    NSE_UNIVERSE = load_nifty500_symbols("ind_nifty500list.csv")

    results = []

    for stock in NSE_UNIVERSE:
        res = scan_stock(stock)
        if res:
            results.append(res)

    if not results:
        print("❌ No stocks qualified today.")
        return

    df = pd.DataFrame(results)
    df = df.sort_values("1M_Return_%", ascending=False)

    print(df.to_string(index=False))

    filename = f"momentum_watchlist.csv"
    df.to_csv(filename, index=False)
    print(f"\n✅ Watchlist saved to {filename}")

# -----------------------------
if __name__ == "__main__":
    main()
