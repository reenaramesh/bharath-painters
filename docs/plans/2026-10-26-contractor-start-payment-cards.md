# Contractor start and payment cards implementation plan

**Goal:** Contractor starts work independently; schedule finance and work lines use concise, balanced cards.
**Approved:** User approved the proposed design, then requested optional suggestions without default steps.
**Architecture:** Change the existing contractor-owned START transition and both page entry points. Keep payment and acceptance fields independent. Retain locking, ownership and terminal-state checks. Use existing visual tokens and native disclosures.
**Workspace:** Preserve this working copy's existing changes; no commit, push or deployment.

- [x] Add and run regressions for pending/unpaid/unassigned starts, non-owner denial, terminal-state denial and independent acceptance/payment records.
- [x] Change backend START to accept PENDING/CONFIRMED, without quotation approval, date, payment or painter gates. Do not change painter consent or automatically accept dates.
- [x] Update both contractor Start controls and hints; retain request locking and inline errors.
- [x] Render three equal-width detail cards, concise amount/status and short receipt details. Stack on mobile.
- [x] Simplify line cards and step rows, preserve optional suggestions and blank initial steps.
- [x] Run focused backend/frontend tests, lint/build and disposable Python Playwright desktop/mobile verification; inspect screenshots.
