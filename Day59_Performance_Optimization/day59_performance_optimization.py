"""
Day 59 - Performance Optimization
Topics: timeit | cProfile | Vectorization vs Loops | .apply() vs Vectorized | pd.eval()
Finance Context: NSE Trade Data - 500 rows (RELIANCE, TCS, INFY, HDFC, WIPRO, etc.)
"""

import pandas as pd
import numpy as np
import timeit
import cProfile
import pstats
import io
import time
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# ============================================================
# SECTION 1: LOAD DATA
# ============================================================
print("=" * 60)
print("DAY 59 - PERFORMANCE OPTIMIZATION")
print("=" * 60)

df = pd.read_excel("day59_trade_data.xlsx", sheet_name="Trade_Data")
print(f"\n[+] Data loaded: {df.shape[0]} rows, {df.shape[1]} columns")
print(f"    Columns: {list(df.columns)}")
print(f"    Memory: {df.memory_usage(deep=True).sum() / 1024:.1f} KB")

# ============================================================
# SECTION 2: timeit — Measure Execution Time Precisely
# ============================================================
# timeit runs your code many times and returns the TOTAL time.
# It avoids one-off measurement noise by repeating the test.
# timeit.timeit(stmt, number=N) runs stmt N times and returns total seconds.
print("\n" + "=" * 60)
print("SECTION 2: timeit — Timing Code Accurately")
print("=" * 60)

# --- SLOW: Python for-loop to calculate P&L ---
def pnl_with_loop(dataframe):
    """Calculate profit/loss per trade using a Python loop (SLOW)."""
    results = []
    for i in range(len(dataframe)):
        buy = dataframe.iloc[i]["Buy_Price"]    # .iloc[i] accesses row by position
        sell = dataframe.iloc[i]["Sell_Price"]  # Very slow — not vectorized
        vol = dataframe.iloc[i]["Volume"]
        pnl = (sell - buy) * vol
        results.append(pnl)
    return results

# --- FAST: pandas vectorized operation ---
def pnl_vectorized(dataframe):
    """Calculate profit/loss using vectorized pandas (FAST)."""
    return (dataframe["Sell_Price"] - dataframe["Buy_Price"]) * dataframe["Volume"]
    # Entire column operations in one step — C-speed under the hood

# Measure loop time
loop_time = timeit.timeit(
    lambda: pnl_with_loop(df),
    number=10      # Run 10 times and get total
)

# Measure vectorized time
vec_time = timeit.timeit(
    lambda: pnl_vectorized(df),
    number=10
)

print(f"\n  Loop method     (10 runs): {loop_time:.4f} seconds")
print(f"  Vectorized method (10 runs): {vec_time:.4f} seconds")
print(f"  Speedup factor: {loop_time / vec_time:.1f}x faster with vectorization")

# ============================================================
# SECTION 3: cProfile — Find WHERE Your Code is Slow
# ============================================================
# cProfile is Python's built-in profiler.
# It tells you: which functions ran, how many times, and how long each took.
# Think of it as an X-ray of your code.
print("\n" + "=" * 60)
print("SECTION 3: cProfile — Profiling Functions")
print("=" * 60)

def full_trade_analysis(dataframe):
    """Complete trade analysis pipeline — we will profile this."""
    # Step 1: Calculate P&L
    dataframe = dataframe.copy()
    dataframe["PnL"] = (dataframe["Sell_Price"] - dataframe["Buy_Price"]) * dataframe["Volume"]

    # Step 2: Classify trade outcome
    dataframe["Outcome"] = dataframe["PnL"].apply(
        lambda x: "PROFIT" if x > 0 else ("LOSS" if x < 0 else "BREAKEVEN")
    )

    # Step 3: Group by sector and calculate stats
    sector_stats = dataframe.groupby("Sector").agg(
        Total_PnL=("PnL", "sum"),
        Avg_PnL=("PnL", "mean"),
        Trade_Count=("PnL", "count"),
        Win_Rate=("PnL", lambda x: (x > 0).sum() / len(x) * 100)
    ).round(2)

    # Step 4: Group by trade type
    type_stats = dataframe.groupby("Trade_Type")["PnL"].describe()

    return dataframe, sector_stats, type_stats

# Run cProfile and capture the output
profiler = cProfile.Profile()
profiler.enable()
result_df, sector_df, type_df = full_trade_analysis(df)
profiler.disable()

# pstats sorts and formats the profiler output
stream = io.StringIO()           # Capture output to string instead of printing raw
stats = pstats.Stats(profiler, stream=stream)
stats.sort_stats("cumulative")   # Sort by cumulative time (most expensive first)
stats.print_stats(10)            # Print top 10 slowest functions

print("\n  cProfile Output (Top 10 slow calls):")
print("  " + "-" * 50)
profile_output = stream.getvalue().split("\n")
for line in profile_output[4:16]:  # Skip header lines
    print("  " + line)

print("\n  Sector-wise P&L Summary:")
print(sector_df.to_string())

# ============================================================
# SECTION 4: .apply() vs Vectorized — The Key Difference
# ============================================================
# .apply() is a Python-level loop over rows/columns — it's slow.
# Vectorized = using built-in pandas/numpy functions on entire columns.
# Rule: Always vectorize first, use .apply() only as a last resort.
print("\n" + "=" * 60)
print("SECTION 4: .apply() vs Vectorized Operations")
print("=" * 60)

df_work = df.copy()

# METHOD 1: .apply() — Row-by-row, Python-speed (SLOW)
def classify_with_apply(dataframe):
    def categorize_pnl(row):
        pnl = (row["Sell_Price"] - row["Buy_Price"]) * row["Volume"]
        if pnl > 10000:
            return "HIGH_PROFIT"
        elif pnl > 0:
            return "LOW_PROFIT"
        elif pnl > -10000:
            return "LOW_LOSS"
        else:
            return "HIGH_LOSS"
    return dataframe.apply(categorize_pnl, axis=1)  # axis=1 means row-by-row

# METHOD 2: np.select() — Vectorized conditional (FAST)
def classify_vectorized(dataframe):
    pnl = (dataframe["Sell_Price"] - dataframe["Buy_Price"]) * dataframe["Volume"]
    conditions = [
        pnl > 10000,
        pnl > 0,
        pnl > -10000,
        pnl <= -10000
    ]
    choices = ["HIGH_PROFIT", "LOW_PROFIT", "LOW_LOSS", "HIGH_LOSS"]
    return np.select(conditions, choices, default="UNKNOWN")
    # np.select evaluates all conditions at C-speed without looping

# Time both methods
apply_time = timeit.timeit(lambda: classify_with_apply(df_work), number=5)
vec_time2  = timeit.timeit(lambda: classify_vectorized(df_work), number=5)

print(f"\n  .apply() method  (5 runs): {apply_time:.4f} seconds")
print(f"  np.select vectorized (5 runs): {vec_time2:.4f} seconds")
print(f"  Speedup: {apply_time / vec_time2:.1f}x faster")

# Add classification column
df_work["PnL"] = (df_work["Sell_Price"] - df_work["Buy_Price"]) * df_work["Volume"]
df_work["PnL_Category"] = classify_vectorized(df_work)

print("\n  Sample (PnL Category distribution):")
print("  " + str(df_work["PnL_Category"].value_counts().to_dict()))

# ============================================================
# SECTION 5: pd.eval() — Fast Multi-Column Expressions
# ============================================================
# pd.eval() evaluates string expressions using numexpr under the hood.
# Faster than Python math for complex multi-column calculations.
# Avoids creating intermediate arrays — saves memory and time.
print("\n" + "=" * 60)
print("SECTION 5: pd.eval() — Expression Evaluation Engine")
print("=" * 60)

df_calc = df.copy()

# Standard Python/pandas way (creates intermediate columns)
def standard_calc(dataframe):
    d = dataframe.copy()
    d["PnL"]             = (d["Sell_Price"] - d["Buy_Price"]) * d["Volume"]
    d["PnL_Pct"]         = (d["Sell_Price"] - d["Buy_Price"]) / d["Buy_Price"] * 100
    d["Trade_Value"]     = d["Buy_Price"] * d["Volume"]
    d["Net_Brokerage"]   = d["Trade_Value"] * 0.0003     # 0.03% brokerage
    d["STT"]             = d["Trade_Value"] * 0.001      # 0.1% STT (delivery)
    d["Net_PnL"]         = d["PnL"] - d["Net_Brokerage"] - d["STT"]
    return d

# pd.eval() way — evaluates as one compiled expression
def eval_calc(dataframe):
    d = dataframe.copy()
    d.eval("PnL           = (Sell_Price - Buy_Price) * Volume", inplace=True)
    d.eval("PnL_Pct       = (Sell_Price - Buy_Price) / Buy_Price * 100", inplace=True)
    d.eval("Trade_Value   = Buy_Price * Volume", inplace=True)
    d.eval("Net_Brokerage = Trade_Value * 0.0003", inplace=True)
    d.eval("STT           = Trade_Value * 0.001", inplace=True)
    d.eval("Net_PnL       = PnL - Net_Brokerage - STT", inplace=True)
    return d

std_time  = timeit.timeit(lambda: standard_calc(df_calc), number=20)
eval_time = timeit.timeit(lambda: eval_calc(df_calc), number=20)

print(f"\n  Standard Python calc (20 runs): {std_time:.4f} seconds")
print(f"  pd.eval() calc      (20 runs): {eval_time:.4f} seconds")
print(f"  Speedup: {std_time / eval_time:.2f}x")

final_df = eval_calc(df_calc)
print("\n  Sample — Net P&L columns (first 5 rows):")
print(final_df[["Stock", "Trade_Type", "PnL", "Net_Brokerage", "STT", "Net_PnL"]].head(5).to_string(index=False))

# ============================================================
# SECTION 6: EXPORT BENCHMARK RESULTS TO EXCEL
# ============================================================
print("\n" + "=" * 60)
print("SECTION 6: Export Results to Excel")
print("=" * 60)

wb = load_workbook("day59_trade_data.xlsx")

# --- Sheet: Performance Benchmarks ---
if "Benchmarks" in wb.sheetnames:
    del wb["Benchmarks"]
ws_bench = wb.create_sheet("Benchmarks")

bench_data = [
    ["Method", "Runs", "Total Time (s)", "Per Run (ms)", "Speedup vs Slow"],
    ["Loop (P&L)", 10, round(loop_time, 4), round(loop_time/10*1000, 2), "1.0x (baseline)"],
    ["Vectorized (P&L)", 10, round(vec_time, 4), round(vec_time/10*1000, 2), f"{loop_time/vec_time:.1f}x"],
    ["apply() (classify)", 5, round(apply_time, 4), round(apply_time/5*1000, 2), "1.0x (baseline)"],
    ["np.select (classify)", 5, round(vec_time2, 4), round(vec_time2/5*1000, 2), f"{apply_time/vec_time2:.1f}x"],
    ["Standard calc", 20, round(std_time, 4), round(std_time/20*1000, 2), "1.0x (baseline)"],
    ["pd.eval() calc", 20, round(eval_time, 4), round(eval_time/20*1000, 2), f"{std_time/eval_time:.2f}x"],
]

hdr_fill = PatternFill("solid", start_color="1F3864")
hdr_font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
alt = PatternFill("solid", start_color="EBF3FB")

for r_idx, row in enumerate(bench_data, 1):
    for c_idx, val in enumerate(row, 1):
        cell = ws_bench.cell(row=r_idx, column=c_idx, value=val)
        cell.font = hdr_font if r_idx == 1 else Font(name="Arial", size=9)
        cell.fill = hdr_fill if r_idx == 1 else (alt if r_idx % 2 == 0 else PatternFill("solid", start_color="FFFFFF"))
        cell.alignment = Alignment(horizontal="center")

for i, w in enumerate([28, 8, 18, 16, 20], 1):
    ws_bench.column_dimensions[get_column_letter(i)].width = w

# --- Sheet: Final Trade Analysis ---
if "Trade_Analysis" in wb.sheetnames:
    del wb["Trade_Analysis"]
ws_anal = wb.create_sheet("Trade_Analysis")

cols_export = ["Date", "Stock", "Sector", "Trade_Type", "PnL", "PnL_Pct", "Net_Brokerage", "STT", "Net_PnL"]
export_df = final_df[cols_export].round(2)

headers_anal = list(export_df.columns)
for c_idx, h in enumerate(headers_anal, 1):
    cell = ws_anal.cell(row=1, column=c_idx, value=h)
    cell.font = hdr_font
    cell.fill = hdr_fill
    cell.alignment = Alignment(horizontal="center")

for r_idx, row in export_df.iterrows():
    row_num = r_idx + 2
    for c_idx, val in enumerate(row.values, 1):
        cell = ws_anal.cell(row=row_num, column=c_idx, value=val)
        cell.font = Font(name="Arial", size=9)
        cell.fill = alt if row_num % 2 == 0 else PatternFill("solid", start_color="FFFFFF")
        cell.alignment = Alignment(horizontal="center" if c_idx <= 4 else "right")
        if c_idx in [5, 7, 8, 9]:  # money columns
            cell.number_format = '₹#,##0.00'
        if c_idx == 6:  # percentage
            cell.number_format = '0.00"%"'

for i, w in enumerate([14, 14, 16, 14, 14, 12, 16, 12, 14], 1):
    ws_anal.column_dimensions[get_column_letter(i)].width = w
ws_anal.freeze_panes = "A2"

wb.save("day59_trade_data.xlsx")
print("\n  [+] Benchmarks sheet written")
print("  [+] Trade_Analysis sheet written")
print("\n  Summary:")
print(f"    Total trades analyzed : {len(final_df)}")
print(f"    Total Net P&L         : ₹{final_df['Net_PnL'].sum():,.2f}")
print(f"    Profitable trades     : {(final_df['Net_PnL'] > 0).sum()} / {len(final_df)}")
print(f"    Win rate              : {(final_df['Net_PnL'] > 0).mean()*100:.1f}%")
print(f"    Best trade (Net)      : ₹{final_df['Net_PnL'].max():,.2f}")
print(f"    Worst trade (Net)     : ₹{final_df['Net_PnL'].min():,.2f}")

print("\n" + "=" * 60)
print("  Day 59 Complete.")
print("=" * 60)
