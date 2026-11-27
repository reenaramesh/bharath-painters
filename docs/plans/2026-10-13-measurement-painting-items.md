# Measurement to Sqft Painting Items Implementation Plan

**Goal:** Use saved classified surfaces to create room-based painting items in the existing calculator and quotation flow.

**Architecture:** Preserve measurement endpoints, saved net areas, JSON specification metadata, pricing and legacy draft identities. Store classification per surface using existing work_area; store painting process and assignment identity in existing specification_details. Texture uses the supported OTHER surface with the Texture Walls label, not a new database enum.

**Tech stack:** React, existing Bharath UI/modal styles, Django REST, Node targeted tests, Python Playwright.

- [x] Test mixed classifications, duplicate assignments, texture net totals and metadata round trips.
- [x] Extend assignment utilities with optional area/version identity while preserving legacy behavior.
- [x] Add reusable room/category Add/Edit Painting Item popup, process, contractor rate and confirmation on removal.
- [x] Enable all classified saved surfaces in new Sqft drafts and preserve legacy saved quotation workflows.
- [x] Add calculator Painting Area controls and category totals; preserve classifications on edits.
- [x] Protect measurement-version changes with confirmation and retain item data until explicit choice.
- [x] Verify existing API payloads, draft restore, imports/build and popup layouts at 360/390/490/768/1440.
- [x] Record integrations, modified files, blockers and deferred full regression testing.

No migrations or backend contracts will be changed without approval. Lumpsum is outside this change. Browser fixtures do not prove authenticated persistence.
