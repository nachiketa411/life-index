# Search evaluation

Scored on the fictional sample data: 26 chunks and 9 answerable questions.
A question passes only if all its evidence is in the top 5 results.

| # | Date | Change | Model | Questions | Recall@5 |
|---|---|---|---|---|---|
| 1 | 2027-01-01 | Baseline: vector search only | all-MiniLM-L6-v2 | 7 of 9 | 12 of 14 |

## Notes

**1. Baseline.** Two misses:
- q03: the incident review ranked 24th for "lead people". The model doesn't link the two.
- q09: the October 2026 journal entry ranked 11th. Search ignores dates.