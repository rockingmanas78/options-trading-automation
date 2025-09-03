import yfinance as yf
import pandas as pd
from utils.path_utils import get_data_path

ticker = "^NSEBANK"
start_date = "2023-01-01"
end_date_inclusive = "2025-09-02"

end_date_exclusive = (pd.to_datetime(end_date_inclusive) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
print(end_date_exclusive)

raw = yf.download(
    ticker,
    start=start_date,
    end=end_date_exclusive,      # yfinance end is EXCLUSIVE
    interval="1d",
    auto_adjust=True,
    progress=False,
    group_by="column"            # harmless; keeps fields as first level
)

# 🔧 NEW: flatten MultiIndex columns (keeps just the field names: Open/High/Low/Close/Volume)
if isinstance(raw.columns, pd.MultiIndex):
    raw.columns = raw.columns.get_level_values(0)   # or: raw = raw.droplevel(1, axis=1)
# (pandas tip: get_level_values/droplevel for MultiIndex). :contentReference[oaicite:1]{index=1}

if raw.empty:
    raise ValueError("No data fetched. Check ticker or date range.")

# proceed unchanged
df = raw[['Close']].copy()
df = df[~df.index.duplicated(keep='last')]
df.index = pd.to_datetime(df.index, errors='coerce')
df = df[df.index.notna()]
df = df.rename_axis('Date').reset_index()

df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
df = df.dropna(subset=['Date', 'Close']).sort_values('Date')
df = df.drop_duplicates(subset=['Date'], keep='last')

out = df.copy()
out['Date'] = out['Date'].dt.strftime('%d-%m-%Y')
out = out[['Date', 'Close']]

output_file = get_data_path("banknifty_close2.csv")
out.to_csv(output_file, index=False)

assert not (out['Date'].eq('') | out['Date'].isna()).any(), "Found blank dates after save."
print(f"Data saved to {output_file} ({len(out)} rows, {out.iloc[0,0]} → {out.iloc[-1,0]})")

# import yfinance as yf
# import pandas as pd
# import os
# from utils.path_utils import get_data_path

# ticker_symbol = "^NSEBANK"  # Bank Nifty
# start_date = "2023-01-01"
# end_date = "2025-08-30"
# output_file = get_data_path("banknifty_close2.csv")  

# # Download data
# data = yf.download(ticker_symbol, start=start_date, end=end_date)

# if data.empty:
#     raise ValueError("No data fetched. Check ticker or date range.")

# # format
# data.reset_index(inplace=True)
# data['Date'] = data['Date'].dt.strftime('%d-%m-%Y')

# data = data[['Date', 'Close']]


# data.to_csv(output_file, index=False)

# print(f"Data saved successfully to {output_file}")
# print(data.tail())
# print(f"File saved at: {os.path.abspath(output_file)}")
