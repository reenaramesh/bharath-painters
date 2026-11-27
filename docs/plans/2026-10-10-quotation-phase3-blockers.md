# Phase 3 quotation blocker repair plan

**Goal:** Continue reviews without saving; special walls are reachable, restorable and billed once per explicit process. No Phase 4 implementation.

**Architecture:** Keep the existing grouped editor, saved measurement quantities, specification JSON, atomic Draft endpoint and explicit submit endpoint. Continue/back only change local stage. Save Draft persists once; Send requires explicit confirmation and saves the reviewed Draft before submission. Replacement special walls deduct the measured area from standard painting; separately selected service processes retain their area without duplicating the same service.

**Tech stack:** React/Vite, existing UI components, Django REST, Python Playwright with isolated test data.

- [ ] Extend the browser regression to require no request on Continue; reproduce both blockers before edits.
- [ ] Add failing focused group/process tests and Draft save/send tests.
- [ ] Separate Continue/Save controls, guard duplicate save calls, retain unsaved-change protection and expose explicit Send using the current endpoint.
- [ ] Add visible Special Wall entry and reuse its room/wall/material dialog. Preserve process allocation as optional specification metadata with legacy defaults; validate duplicates in frontend/backend.
- [ ] Verify special deletion, recalculation, restoration, discounts, preview/PDF and failed saves in isolated browser/backend tests.
- [ ] Capture and inspect 360/390/430/768/1440 layouts; run relevant regressions, build and lint; deliver exact files/results/remaining limits.

Historical snapshots, customer records, statuses and database schema stay intact. Checkpoint: `refs/checkpoints/quotation-blockers-2026-10-10`.
