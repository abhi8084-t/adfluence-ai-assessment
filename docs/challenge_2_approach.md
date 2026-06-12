# Challenge 2 Approach

The optimizer performs brute-force subset enumeration over the creator pool.
For the assignment dataset of 6 creators, this checks all non-empty subsets and
therefore returns the globally optimal valid cohort.

For each cohort:

1. Build bidirectional conflict constraints from `conflict_ids`.
2. Reject cohorts containing any conflicting pair.
3. Compute effective cost, applying the 10% group discount only when cohort size is greater than 2.
4. Reject cohorts whose effective cost exceeds `max_budget`.
5. Compute raw synergy score using Jaccard topic overlap:
   `creator.reach * (1.0 + jaccard)`.
6. Return the valid cohort with the highest raw score.

The Streamlit UI sends only `target_topics` and `max_budget`. If an API caller
does not provide a custom `creators` list, the backend loads the default creator
pool from `app/challenge_2/data/default_creators.json`.

Scalability note: this exact `O(2^n)` approach is appropriate for the small
assessment dataset. For hundreds of creators, the same constraints would be
better modeled with an integer linear program, branch-and-bound search, or a
budget-aware heuristic for approximate ranking.
