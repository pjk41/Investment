import yfinance as yf
import pandas as pd

symbol = "RELIANCE.NS"
print(f"Fetching for: {symbol}")

df = yf.download(symbol, period="60d", interval="1d", progress=False)
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

print("\nDataframe tail:")
print(df.tail(10))
print("\nLast index (data last timestamp):", df.index[-1])

# Weekly resample
ohlc = df.resample('W-FRI').agg({
    'Open': 'first',
    'High': 'max',
    'Low': 'min',
    'Close': 'last'
}).dropna()

print("\nWeekly OHLC tail:")
print(ohlc.tail(6))
print("\nWeekly OHLC last index:", ohlc.index[-1])

# show if last candle is considered complete vs partial
print("\nUsing last completed candle ohlc.iloc[-2]:")
print(ohlc.iloc[-2])

# show current close vs daily last close
print("\nCurrent daily last Close:", df['Close'].iloc[-1])
