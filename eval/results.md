# Search evaluation

Scored on the fictional sample data: 26 chunks and 9 answerable questions.

- **Questions:** all the evidence for the question is in the top 5 results.
- **Recall@5:** pieces of evidence found in the top 5.
- **Ranked 1st:** pieces of evidence that came first.

| # | Date | Change | Model | Questions | Recall@5 | Ranked 1st |
|---|---|---|---|---|---|---|
| 1 | 2027-01-01 | Baseline: vector search only | all-MiniLM-L6-v2 | 7 of 9 | 12 of 14 | 6 of 14 |
| 2 | 2027-01-01 | Added a date filter | all-MiniLM-L6-v2 | 8 of 9 | 13 of 14 | 7 of 14 |
| 3 | 2027-01-01 | Changed the embedding model | bge-base-en-v1.5 | 9 of 9 | 14 of 14 | 9 of 14 |

## Notes

**1. Baseline.** Two misses:
- q03: the incident review ranked 24th for "lead people". The model didn't link the two.
- q09: the October 2026 journal entry ranked 11th, because search ignored dates.

**2. Date filter.** q09 moved from 11th to 1st, and no other rank changed.
The dates were added to the question by hand, so this tests the filter, not
whether LifeIndex can work out dates from a question.

**3. bge-base-en-v1.5.** The q03 incident review moved from 24th to 5th.
Two pieces of evidence got worse: one in q07 (1st to 4th) and one in q08 (1st to 2nd).
I kept this model because more evidence ranked first overall.

## Limits

- The test set is small, so one changed answer moves the score a lot.
- Search now gets full marks, so harder questions are needed to measure further improvements.
- The top 5 is almost a fifth of all 26 chunks, which makes this easier than a real collection.