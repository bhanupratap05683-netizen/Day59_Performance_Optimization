# Day 59 — Performance Optimization

**Roadmap Phase:** Phase 4 — Excel + Python Integration  
**Date:** June 21, 2026  
**Focus:** Vectorization vs Loops · timeit · cProfile · pd.eval()

---

## What This Does

Benchmarks four performance optimization techniques against real NSE trade data (500 rows, 15 Indian stocks). Measures actual speed differences and exports benchmark results directly to Excel.

## Files

| File | Purpose |
|---|---|
| `day59_performance_optimization.py` | Main script — all 5 optimization sections |
| `day59_trade_data.xlsx` | Input + output (3 sheets: Trade_Data, Benchmarks, Trade_Analysis) |

## Key Results (Local Machine)

| Comparison | Speedup |
|---|---|
| Loop vs Vectorized (P&L calc) | **266x faster** |
| `.apply()` vs `np.select()` | **7.8x faster** |
| Standard calc vs `pd.eval()` | Marginal (pd.eval gains at 1M+ rows) |

## Concepts Covered

- `timeit.timeit()` — precise execution timing across N runs
- `cProfile` + `pstats` — function-level profiling, sorted by cumulative time
- Vectorized operations — pandas/numpy operating on full columns at C-speed
- `np.select()` — vectorized conditional classification (replaces `.apply()`)
- `pd.eval()` — expression engine, avoids intermediate arrays (effective at scale)

## How to Run

```bash
# Install dependency (if needed)
pip install openpyxl pandas numpy

# Run
python day59_performance_optimization.py
```

Output: Updated `day59_trade_data.xlsx` with `Benchmarks` and `Trade_Analysis` sheets.

## Portfolio Connection

Performance optimization is a **core data engineer skill**. This directly supports:
- The Day 78 Financial Dashboard (processes large live datasets efficiently)
- Any production automation pipeline where slow loops become bottlenecks
- Interview questions: *"How would you speed up a slow pandas script?"*

---

**GitHub:** `bhanupratap05683-netizen / python-excel-automation-roadmap`  
**Next:** Day 60 — Introduction to APIs (REST basics, requests library)
