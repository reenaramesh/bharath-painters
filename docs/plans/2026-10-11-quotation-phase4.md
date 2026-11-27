# Quotation Phase 4 — documents, authenticated sharing and revisions

Continue the approved quotation work without new pricing engines, migrations or changes to issued records. Baseline: Phase 3 readiness report and unified-builder report. Work on the existing dirty application baseline, preserved at `refs/checkpoints/quotation-phase4-2026-10-11` (216cd594f05479895f6f65e5568904c415f779d6), on branch `feature/quotation-phase4-2026-10-11`. The normal Git index remains untouched.

1. Reproduce snapshot/display mismatches and incomplete revision comparisons with focused backend tests.
2. Reuse commercial snapshots for customer/property labels and PDF values; retain intentional empty fields and legacy missing-key fallbacks. Align portal scope captions with the existing PDF/detail label utility. Preserve historical PDF headings and saved financial values.
3. Extend existing revision summaries with scope/specification, discount and net-value changes. Add an additive read-only version list to existing authorized detail responses; customer responses must exclude unsent Drafts and foreign records. Show shared responsive history/change components in contractor and customer views.
4. Guard pending customer actions against repeated clicks, keeping existing confirmation and backend transitions. Verify existing authenticated share links, PDF, acceptance/rejection/revision and historical isolation; do not send real WhatsApp/email messages.
5. Run focused quotation frontend/backend suites and isolated native Chromium verification at 360/390/430/768/1440px; capture and inspect images. Report completed versus pending capabilities.

Later decisions: public revocable links, server delivery/receipts, contractor cancellation, viewed/expiry policy and signatures. These are not silently introduced in this batch. Friendly group titles in historical PDF output remain unchanged; existing surface/room captions are made consistent across views.

Verification: backend `quotations.test_phase4` plus identity/Draft/Phase 3/revision regressions; frontend existing shared-builder/pricing suites plus document UI tests; scoped lint/build; native Python Playwright with synthetic isolated database and generated PDF extraction. No deployment or production writes.
