# Settlement Inventory Lens (private analytical build)

[Open interactive demo](https://rydham-ops-dec21.vercel.app/settlement-inventory-lens) · [Design notes](DESIGN.md)

![Rendered dashboard preview](preview.png)

**Question.** Which delivery instructions could clear if the settlement desk had until 14:00 rather than 13:00 to use a pending securities-loan return?

**Method.** A reproducible SQLite event ledger reconstructs every instruction's coverage for three cutoff scenarios. Run `python audit.py` (Python 3.9+, standard library only, no network). It generates the facts in memory rather than requiring a binary download. Allow roughly 500 MB of memory. The checked result is written to `decisions.json`; the verification output shows the actual SQL plan and totals.

## Data contract

6,000,000 entirely synthetic ledger facts at primary key `(instruction,kind)`; 1,500,000 independent fictional instructions each have exactly four facts.

| kind | Event | Quantity source |
|---|---|---|
| 0 | Gross opening units at 08:00 | 750–2,150 units, including units on loan |
| 1 | Higher-priority reservation | Synthetic 80–600 units capped to opening less loaned; assigned before all cutoffs |
| 2 | Loan return | 40–500 units, unavailable until its posted minute |
| 3 | New delivery obligation | 620–1,920 units |

The deterministic seed/offset is 314159; the SQL file specifies all modular quantity and time functions. Market and asset labels are modeled cohorts, not actual settlement arrangements. All minutes use one synthetic local clock starting at 08:00; 300/360/420 mean 13:00/14:00/15:00. The obligation is assessed at the selected cutoff; minute 300 on its event records the nominal baseline, not a forced execution at 13:00.

Available = opening − reserved − loaned + returned-on-or-before-cutoff. Short = max(0, obligation − available). A delivery with any shortfall is counted once. Units are gross security units, not dollars or risk-weighted measures. Use filtered cohorts for like-for-like interpretation across assets. This is not a model of shared pool allocation, partial recalls, queue reordering, contractual cutoffs, settlement finality, timezone conversion, prices or a real firm's operations. Extending a desk's review window cannot be treated as authority to extend a market deadline.

## JSON

- `facts`, `instructions`, `seed`, `grain`, `units` describe the generated source.
- `baseline`, `comparison`, `totals` supply all-scope results (baseline cutoff 300, comparison 360).
- `cohorts`: 36 market × asset × cutoff rows with `instructions`, `dueShares`, `shortInstructions`, `shortShares`, `returnedShares`. Sum quantities and counts for filters; recalculate rates from the filtered denominator.
- `evidence`: up to two actual generated instructions per market/asset whose loan return clears a baseline shortfall by the 360-minute comparison. Evidence is deliberately selected, not representative. The sample supports cutoff drill-down: at any cutoff recompute from opening, reserved, loaned, recallMinute and due.
- `checks`: cross-engine parity coverage, ledger key, observed SQL EXPLAIN QUERY PLAN.

## Verification

The generator verifies cardinality, complete event sets and both aggregation paths. A separately written direct Python aggregation checks every SQL market/asset/cutoff combination, rather than checking SQL against output produced by SQL. Generated inputs are identical across the cutoff alternatives; the only changing condition is when returned stock becomes available. No broker, CSD, custodian or employer data was read.

