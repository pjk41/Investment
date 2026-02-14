import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
# import requests
# import zipfile
# import io
from tabulate import tabulate

# ================= CONFIG =================
TIMEFRAME = "W"       # "W" = Weekly, "M" = Monthly
MOMENTUM_PCT = 10     # 10 / 15 / 20
EMA_PERIOD = 20       # 20 or 50
RSI_PERIOD = 14
# =========================================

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
        period="18mo",
        interval="1d",
        auto_adjust=False,
        progress=False
    )

    if df.empty or len(df) < 100:
        return None

    # -------- FIX MULTI-INDEX ISSUE --------
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    open_ = df["Open"]
    high = df["High"]
    low = df["Low"]
    close = df["Close"]

    # -------- DAILY EMA --------
    ema = close.ewm(span=EMA_PERIOD, adjust=False).mean().iloc[-1].item()

    # -------- RESAMPLE --------
    tf = "W-FRI" if TIMEFRAME == "W" else "ME"
    ohlc = df.resample(tf).agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last"
    }).dropna()

    if len(ohlc) < 3:
        return None

    # Use the most recent completed TF candle. Previously this used iloc[-2]
    # which skipped the latest completed candle and produced older results.
    last = ohlc.iloc[-1]

    last_open = last["Open"].item()
    last_close = last["Close"].item()
    last_high = last["High"].item()

    # -------- MOMENTUM --------
    momentum_pct = ((last_close / last_open) - 1) * 100
    if momentum_pct < MOMENTUM_PCT:
        return None

    # -------- RSI --------
    rsi_series = compute_rsi(ohlc["Close"], RSI_PERIOD)
    # Use the latest RSI value corresponding to the chosen TF close
    rsi_value = rsi_series.iloc[-1].item()

    # Require TF RSI to be greater than 50 (user requirement). Also guard
    # against NaN RSI (insufficient data)
    if pd.isna(rsi_value) or rsi_value <= 50:
        return None

    # -------- ENTRY --------
    current_price = close.iloc[-1].item()
    entry_ready = current_price > last_high

    if current_price <= ema:
        return None

    return {
        "Symbol": symbol,
        "TF": "Weekly" if TIMEFRAME == "W" else "Monthly",
        "TF_Open": round(last_open, 2),
        "TF_High": round(last_high, 2),
        "TF_Low": round(last["Low"].item(), 2),
        "TF_Close": round(last_close, 2),
        "Momentum_%": round(momentum_pct, 2),
        "EMA": round(ema, 2),
        "RSI": round(rsi_value, 1),
        "ENTRY_READY": "YES" if entry_ready else "NO"
    }

def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


# -----------------------------
def main():
    print("\n📈 NSE MOMENTUM SCANNER")
    #print(f"Criteria: 1M Return ≥ {MIN_1M_RETURN}% | Above 20 EMA\n")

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
    df = df.sort_values("Momentum_%", ascending=False)

    print(tabulate(df, headers="keys", tablefmt="psql", showindex=False))

    filename = f"momentum_watchlist.csv"
    df.to_csv(filename, index=False)
    print(f"\n✅ Watchlist saved to {filename}")

# -----------------------------
if __name__ == "__main__":
    main()
