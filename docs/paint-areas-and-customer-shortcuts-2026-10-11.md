# Paint Areas and customer mobile shortcuts — 11 October 2026

Edit/Create Paint Areas now selects surfaces directly on the Remaining surface areas cards. Available, selected and remaining quantities update with room selection. A room-by-room remaining selection balance sits below the room checkboxes. The separate surface carousel and top Services Master shortcut were removed.

The Paint Areas Service dropdown was removed while existing saved service references are retained. The special-wall service selector remains available for distinct processes such as primer. Category, product and brand support existing records or custom entries with explicit Save to Service Master checkboxes. Description retains its existing save-for-future option. These options take effect only on explicit quotation Draft save; Save Paint Areas and Continue update local editor state.

Customer Dashboard top quick actions now use a single horizontal scrolling row below 768px. All shortcut buttons/links, their permissions and desktop layout are preserved. Only the customer dashboard's scoped CSS was changed for this request.

## Files changed

Application:

- `frontend/src/components/GroupedQuotationWorkspace.jsx` — integrated surface selection/balances, scoped Service removal, removed shortcut, custom Master choices and readable custom names.
- `frontend/src/components/grouped-quotation.css` — scoped balance and Master-choice layout.
- `frontend/src/utils/groupedQuotation.js` — validate custom choices and pass existing custom-name/promotion request fields.
- `frontend/src/utils/groupedQuotationDraft.js` — restore custom names and preserve promotion flags through atomic save payloads.
- `frontend/src/pages/QuotationBuilder.jsx` — accept an explicitly entered custom product in the existing material validation.
- `frontend/src/pages/customer-dashboard.css` — contained horizontal mobile shortcut scrolling.

Tests/evidence:

- `frontend/src/utils/groupedQuotation.integration.test.mjs`
- `frontend/src/utils/groupedQuotationDraft.test.mjs`
- `backend/quotations/test_paint_areas_master.py`
- `backend/qa/paint_areas_verification.py`
- This report and `docs/previews/paint-areas/`.

## Verification

- **38 frontend tests passed**, including shared Create/Edit restoration, grouping, custom-field propagation, discounts/calculations, atomic payloads and permissions.
- **30 backend tests passed**, using normal isolated test migrations: Master creation/opt-out/rollback plus existing Draft repair and grouped-scope regressions. Three Master tests were rerun with stronger saved-display-name assertions and passed.
- **Two native Chromium scenarios passed:** Paint Areas edit/save/reopen and customer mobile shortcut scrolling/focus. Captures cover Paint Areas at 360/390/430/768/1440px and shortcuts at 360/390/430px plus desktop. Captured pages have no horizontal document overflow.
- Scoped Oxlint, production build (2,138 modules, 12.76 seconds), Python compilation and scoped whitespace checks passed.

The Paint Areas browser test verifies wall/ceiling multi-selection, special-wall exclusion, room balances, absent duplicate selection UI/Service field/shortcut, all four opt-in Master fields, no persistence on local navigation, atomic Draft save and reopening. The test fixture changes standard scope from 345 to 445 sqft by selecting a saved 100 sqft ceiling; the 125 sqft special wall remains separate. At the saved rate 10, the total becomes 5,700 without duplicate wall billing.

Master tests verify no duplicates on repeated save, no Master creation when checkboxes are unchecked, correct saved names and rates, and complete rollback of both quotation values and newly created Master records on an injected save failure. Unexpected runtime failures still follow the existing server error behaviour; this UI task does not replace backend exception policy.

The shortcut test verifies the strip scrolls horizontally, last links remain reachable by focus, and the same links survive viewport changes. QR scanning and external app sharing were not invoked. Real-device Safari/Android touch gestures were not tested; native Chromium scrolling and responsive layouts were exercised.

Initial failures were test-harness selectors, a repeated-focus assertion and an incorrect expected error response in the injected rollback test. They were corrected without changing production permissions or the atomic save operation.

## Visual evidence

- [Surface selection, 390px](previews/paint-areas/surfaces-and-room-balances-390.png)
- [Remaining room balance, 390px](previews/paint-areas/remaining-room-balances-390.png)
- [Master choices, 390px](previews/paint-areas/materials-top-390.png)
- [Description/coats and future choices, 390px](previews/paint-areas/materials-and-future-masters-390.png)
- [Customer shortcuts, 390px](previews/paint-areas/customer-shortcuts-390.png)
- [Customer shortcuts scrolled, 390px](previews/paint-areas/customer-shortcuts-scrolled-390.png)
- [Desktop customer dashboard](previews/paint-areas/customer-dashboard-1440.png)
- [Paint Areas results](previews/paint-areas/browser-results.json)
- [Shortcut results](previews/paint-areas/customer-shortcuts-results.json)

The dialog body scrolls to show its complete room balances and material fields; screenshot sets include the top and lower sections. No saved quotation record, pricing engine, API contract, production backend implementation or database schema was replaced. All browser mutations use an isolated synthetic database. No deployment or production-data mutation occurred.

Before-edit checkpoint: `refs/checkpoints/paint-areas-2026-10-11` (`efd6eeaf63be2b34200646fc007382c4f459e8b0`). The normal Git index remains untouched. Existing unrelated quotation, Work Order and mobile-app changes were preserved.
