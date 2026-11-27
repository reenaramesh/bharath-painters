# Hourly overtime settings

Approved design: employee-specific OT pay per hour, multiplied directly by approved OT hours. Remove the daily wage and fixed divisor from the web UI. Preserve approved snapshots, history, ownership checks and ledger corrections.

Keep the existing persisted rate/history representation behind a compatibility adapter: expose `overtime_rate_per_hour` and history `hourly_rate`; accept hourly PATCH input and translate only at the persistence boundary. Existing daily API fields retain their meaning for older clients. No schema migration or rewriting of wages is needed. Reject ambiguous mixed hourly/daily input. Blank preserves fallback behavior; explicit zero disables OT pay. Preserve exact historical hourly precision.

1. Add failing backend and frontend tests for direct hourly input, validation, historical snapshots and removal of day controls.
2. Implement the additive API adapter and hourly form/helper/history.
3. Update real browser journey to enter hourly rates; run backend/frontend checks and inspect responsive captures.
4. Document results, stop owned test infrastructure and leave existing web/backend services running.
