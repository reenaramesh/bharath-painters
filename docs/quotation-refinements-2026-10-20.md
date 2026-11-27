# Quotation versions, measurement PDF and shared UI — 20 October 2026

## Implemented behavior

- Quotation document contractor brand/photo and contact details align to the right on desktop (768px+) and left on mobile.
- Area Calculation Report keeps the existing surface rows, room summaries, additions totals and overall totals. A separate **Deduction explanation** includes only effective deductions, their dimensions/percentage, affected surface and before/after net area. Removed the recent broad reconciliation tables and addition/reference item lists. Stored measurements/calculations are unchanged; totals and signatures remain together.
- **Quotations ? open quotation ? Edit quotation** is available for every stage to the verified owner with the existing connected-customer permissions. **Save new version** creates a fresh private Draft. Source rows, prices, responses and work/payment/invoice links remain intact at save time. Existing draft API contracts remain compatible; the web editor uses the new transactional version-save route.
- Each version gets the next family number and freshly mapped room/line IDs. Stale-source saves and foreign/nested IDs are rejected. Repeating an uncertain save uses the same request ID and returns the saved version; changed reuse is rejected. Failed validation rolls back the clone and audit together.
- Sent grouped quotations retain their grouped editor, measurement membership and saved specifications. Manual quotation editing uses the same editor.
- Customer version comparisons skip private drafts. Approval of a newer issued version retains the established handover behavior: existing family schedule/receipts follow the newly approved commercial version. Creating/editing alone does not trigger handover.
- Shared cards have subtle shadows and lightly tinted headers. Shortcut icons use compact pastel tiles and restrained coloured accents; status tones remain semantic. Shared tabs receive consistent active/focus styles. Base text is 14px, section token 16px, page titles 24–28px; mobile inputs remain 16px and control targets remain at least 44px.
- Sign-in has one language selector inside the card near its bottom. Authenticated pages use one compact selector in the top header. Existing public registration/recovery pages retain their one public header selector; Settings has no duplicate. Document-export language controls retain their document-specific function.

## Verification

- Final backend regression run: **65 passed**, including existing draft saves, customer submissions, quotation APIs, contractor schedules and initial version-edit cases.
- Version/privacy/customer-revision run: **16 passed**, including all quotation stages, stale save, ownership, rollback, room/line cloning, idempotent retry, legacy revision numbering, private draft exclusion and approval continuation. These runs overlap and are not a combined unique count. Final focused version/nested-ID validation run: **7 passed**, including correct revised-version notifications and rejection of malformed Unicode/oversized saved IDs.
- Measurement/PDF/legacy/combined suite: **28 passed**; both PDFs rendered and all four pages visually inspected.
- Frontend: **290 passed**; targeted editor tests updated to verify save-as-version and permissions at every stage rather than old Draft-only restrictions.
- Scoped lint, contract typecheck and final production build passed. Computed shared-style checks: **2 passed**, covering hover/focus without movement, readable mobile inputs and white menu-search text.
- Integrated Chromium test passed using the built frontend and real isolated Django APIs: edit a SENT grouped quotation, open preview, save V2, reopen/edit/save V3, verify source preservation; check language placement and logo edges at 360/390/430/768/1440px. **18 screenshots, no page errors and no failed API responses.**
- The final approved-quotation/private-draft scheduling safeguard also passed the backend regression and **27 focused frontend handoff/version checks**.
- Earlier dev-server startup/network-idle waits timed out in the test harness; final verification used the production preview, explicit page readiness and blocked service workers, with successful cleanup. No native-device test was performed; mobile coverage uses browser viewport emulation.
- Independent static review found preview-prop, private-comparison and approval-predecessor issues; corrected and re-reviewed with no further blocking findings. PDF/UI/language static review found no blocking issue.

## References and artifacts

The supplied dashboard screenshot is the authenticated visual reference. The linked deployed dashboard redirects to sign-in, so authenticated production UI was not accessed.

- `output/quotation-refinements/`: test logs, reference capture and integrated browser output.
- `output/navigation-measurement/pdf/`: adjusted and clamped/fractional PDFs plus rendered pages.
- Reusable checks: `qa/quotation_refinements_check.py`, `qa/measurement_pdf_check.py`, `qa/shared_style_check.py`.

No production deployment, commits, native/mobile-app edits or local business data migration is required for these changes. User frontend 5174/backend 8000 are preserved; browser tests route APIs to disposable PostgreSQL fixtures.
