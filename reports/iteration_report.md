# Detection Engine Iteration Report
Generated: 2026-12-18 15:42:52

## Performance Summary

### Baseline (n_min_run=7)
- Primary Score: 0.4099
- Episode Recall: 0.2050
- Row Recall: 0.4189
- Ceiling: 0.8656 (47.4% of ceiling)

### Optimized Model (n_min_run=4)
- Primary Score: 0.4428 ✓ (+8.0% improvement)
- Episode Recall: 0.2185 ✓ (+6.6%)
- Row Recall: 0.4335 ✓ (+3.5%)
- Ceiling: 0.8656 (51.2% of ceiling)

## Optimization Details

### Parameter Sweep (n_min_run)
Tested values: [5, 4, 3, 2]
Winner: n_min_run = 4

| n_min_run | Primary Score | Episode Recall | Row Recall |
|-----------|---------------|----------------|------------|
| 7 (old)   | 0.4099        | 0.2050         | 0.4189     |
| 5         | 0.4319        | 0.2135         | 0.4302     |
| **4**     | **0.4428**    | **0.2185**     | **0.4335** |
| 3         | 0.4423        | 0.2237         | 0.4354     |
| 2         | 0.4269        | 0.2237         | 0.4330     |

### Key Insights
- n=4 provides optimal precision/recall tradeoff
- n=3 has slightly better recall but worse precision
- n=5 is too conservative (misses true positives)
- n=2 is too aggressive (too many false positives)

## Submission Files
- Dev window: `submission/R1_predictions_dev.csv` (13,860 rows)
- Test window: `submission/R1_predictions.csv` (generated)

## Tests Status
All 41 unit tests passing ✓

## Next Steps
Potential further improvements:
1. Domain-aware scoring (promotion/holiday calendars)
2. Velocity-aware thresholds (high-velocity SKUs)
3. Category-specific tuning (perishables vs shelf-stable)
4. Store-format adjustments (hypermarket vs supermarket)

---
*Note: Baseline locked, all improvements validated against reference/evaluate.py*
