# gen_patterns_by_day.py
# Generate PER-DAY pattern CSVs from banknifty_close2.csv
# Output: data/patterns/banknifty_patterns_YYYY-MM-DD.csv
from utils.path_utils import get_data_path
from pathlib import Path
import pandas as pd
import math

# =========================
# CONFIG
# =========================
CSV_NAME        = "banknifty_close2.csv"   # input: Date (dd-mm-YYYY), Close
REVERSAL_BOXES  = 3                        # classic 3-box reversal
SCALE_MODE      = "fixed"                  # "fixed" or "percent"
BOX_SIZE_VALUE  = 100.0                    # used if SCALE_MODE="fixed" (points per box)
BOX_PERCENT     = 1.0                      # used if SCALE_MODE="percent" (e.g., 1% boxes)
ROW_LIMIT       = None                     # None for all rows

# =========================
# Load & clean
# =========================
src_path = get_data_path(CSV_NAME)
df = pd.read_csv(src_path, dtype={"Date": "string"})

# Parse dd-mm-YYYY safely; force numeric Close; clean
df["Date"]  = pd.to_datetime(df["Date"].str.strip(), dayfirst=True, errors="coerce")
df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
df = (df.dropna(subset=["Date", "Close"])
        .sort_values("Date")
        .drop_duplicates(subset=["Date"])
        .reset_index(drop=True))
if ROW_LIMIT:
    df = df.head(ROW_LIMIT)

if df.empty:
    raise ValueError("No valid rows found in banknifty_close2.csv after cleaning.")

close_prices = df["Close"].to_numpy(dtype=float)
dates        = df["Date"].to_numpy()  # pandas Timestamps

# =========================
# Scaling helpers
# =========================
if SCALE_MODE not in {"fixed", "percent"}:
    raise ValueError("SCALE_MODE must be 'fixed' or 'percent'.")

if SCALE_MODE == "fixed":
    if BOX_SIZE_VALUE <= 0:
        raise ValueError("BOX_SIZE_VALUE must be > 0 for fixed scaling.")
    def price_to_box(p: float) -> int:
        return int(math.floor(p / BOX_SIZE_VALUE))
    def box_to_price(b: int) -> float:
        return b * BOX_SIZE_VALUE
else:
    pct = BOX_PERCENT / 100.0
    if pct <= 0:
        raise ValueError("BOX_PERCENT must be > 0 for percent scaling.")
    LOG_BASE  = 1.0 + pct
    LOG_DENOM = math.log(LOG_BASE)
    def price_to_box(p: float) -> int:
        if p <= 0:
            return -10**12  # sentinel; positive prices expected
        return int(math.floor(math.log(p) / LOG_DENOM))
    def box_to_price(b: int) -> float:
        return (LOG_BASE ** b)

# =========================
# Build P&F columns (with per-column dates)
# =========================
columns = []               # list of {"trend": "X"/"O", "boxes": [int indices]}
column_end_dates = []      # date (Timestamp) when column last updated
current_trend = None       # "X" or "O"
current_boxes = []
last_box = None
current_end_date = None

for px, dt in zip(close_prices, dates):
    b = price_to_box(px)

    if last_box is None:
        last_box = b
        current_end_date = dt
        continue

    if current_trend is None:
        if b > last_box:
            current_trend = "X"
            current_boxes = list(range(last_box + 1, b + 1))
            last_box = b
            current_end_date = dt
        elif b < last_box:
            current_trend = "O"
            current_boxes = list(range(last_box - 1, b - 1, -1))
            last_box = b
            current_end_date = dt
        else:
            current_end_date = dt
        continue

    if current_trend == "X":
        if b > last_box:
            current_boxes.extend(range(last_box + 1, b + 1))
            last_box = b
            current_end_date = dt
        elif b <= last_box - REVERSAL_BOXES:
            columns.append({"trend": "X", "boxes": current_boxes})
            column_end_dates.append(current_end_date)
            start = last_box - 1
            current_boxes = list(range(start, b - 1, -1))
            current_trend = "O"
            last_box = b
            current_end_date = dt
        # else: ignore small pullback
    else:  # "O"
        if b < last_box:
            current_boxes.extend(range(last_box - 1, b - 1, -1))
            last_box = b
            current_end_date = dt
        elif b >= last_box + REVERSAL_BOXES:
            columns.append({"trend": "O", "boxes": current_boxes})
            column_end_dates.append(current_end_date)
            start = last_box + 1
            current_boxes = list(range(start, b + 1))
            current_trend = "X"
            last_box = b
            current_end_date = dt
        # else: ignore small bounce

# flush last column
if current_trend and current_boxes:
    columns.append({"trend": current_trend, "boxes": current_boxes})
    column_end_dates.append(current_end_date)

if not columns:
    print("No columns built; try a smaller BOX_SIZE_VALUE or different SCALE_MODE.")
    raise SystemExit(0)

# =========================
# Detect Double Top / Bottom
# =========================
# Rules:
#   Double Top (BUY): X, O, X with max(curr X) > max(prev X)
#   Double Bottom (SELL): O, X, O with min(curr O) < min(prev O)
double_top_buys = []      # (col_idx, breakout_box)
double_bottom_sells = []  # (col_idx, breakdown_box)

for i in range(2, len(columns)):
    prev2, mid, curr = columns[i-2], columns[i-1], columns[i]
    # BUY
    if prev2["trend"] == "X" and mid["trend"] == "O" and curr["trend"] == "X":
        if prev2["boxes"] and curr["boxes"] and (max(curr["boxes"]) > max(prev2["boxes"])):
            breakout_box = max(prev2["boxes"]) + 1
            double_top_buys.append((i, breakout_box))
    # SELL
    if prev2["trend"] == "O" and mid["trend"] == "X" and curr["trend"] == "O":
        if prev2["boxes"] and curr["boxes"] and (min(curr["boxes"]) < min(prev2["boxes"])):
            breakdown_box = min(prev2["boxes"]) - 1
            double_bottom_sells.append((i, breakdown_box))

# =========================
# Build patterns DataFrame
# =========================
patterns = []
for col_idx, b in double_top_buys:
    dt = pd.to_datetime(column_end_dates[col_idx]).date()
    patterns.append({
        "Date": dt.strftime("%Y-%m-%d"),
        "Pattern": "Double Top",
        "Price": round(box_to_price(b), 2),
        "ColumnIndex": col_idx,
    })
for col_idx, b in double_bottom_sells:
    dt = pd.to_datetime(column_end_dates[col_idx]).date()
    patterns.append({
        "Date": dt.strftime("%Y-%m-%d"),
        "Pattern": "Double Bottom",
        "Price": round(box_to_price(b), 2),
        "ColumnIndex": col_idx,
    })

patterns_df = pd.DataFrame(patterns, columns=["Date", "Pattern", "Price", "ColumnIndex"])
if patterns_df.empty:
    print("No patterns detected; no files written.")
    raise SystemExit(0)

# sort, then split per day and write
patterns_df["Date"] = pd.to_datetime(patterns_df["Date"])
patterns_df = patterns_df.sort_values(["Date", "ColumnIndex"]).reset_index(drop=True)

out_dir = Path(get_data_path("patterns"))
out_dir.mkdir(parents=True, exist_ok=True)

written = 0
for day, day_df in patterns_df.groupby(patterns_df["Date"].dt.date, sort=True):
    out_name = f"banknifty_patterns_{day.isoformat()}.csv"
    out_path = out_dir / out_name
    # Ensure Date is ISO string in file
    to_save = day_df.assign(Date=day_df["Date"].dt.strftime("%Y-%m-%d"))[
        ["Date", "Pattern", "Price", "ColumnIndex"]
    ]
    to_save.to_csv(out_path, index=False)
    written += 1
    print(f"Saved {out_path}")

print(f"\nDone. Wrote {written} per-day pattern file(s) to: {out_dir}")
