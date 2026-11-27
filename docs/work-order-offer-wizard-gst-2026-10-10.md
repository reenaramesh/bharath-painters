# Offer Work customer/property wizard and GST verification — 10 October 2026

## Result

Added a responsive wizard to the existing **Offer work to a subcontractor** dialog on `/subcontract-work-orders`, for issuing contractors. It creates independent vendor Drafts through the existing Work Order models, margin engine and atomic pricing save. The existing detail, PDF, issue/share and recipient acceptance workflows remain.

Sequence: **Customer → Property → Quotation → Vendors → Work categories → Margin → GST → Review → explicit Save Draft**.

Back and Continue do not save, issue or share. Customer/property changes clear incompatible downstream selections. Replacing a quotation after work allocation requires confirmation. Back preserves allocations, margin choices and GST choices. Closing warns about unsaved selections.

The installed Bharath Premium UI skill was applied. Module-audit and Bharath-safe-coding were unavailable; repository, permission, transaction and privacy inspection was performed directly. Existing unrelated dirty files and the separate `mobile/` application were preserved.

Tracked-file checkpoint before editing: `refs/checkpoints/work-order-wizard-2026-10-10`, `fca9a27dbf474b8b9f7636d0d782510bba78eaa5`. Pre-existing untracked artifacts remain outside that checkpoint.

## Verified existing behaviour and corrections

| Feature | Previous behaviour | Correction |
| --- | --- | --- |
| Customer/site selection | Flat quotation/vendor picker | Connected-customer name/mobile search; accessible customer properties; eligible property quotation revisions |
| Quotation information | Mainly number/customer/property labels | Number/revision plus saved status, date and amount |
| Vendor assignment | One recipient and complete quotation import | Single or multiple connected vendors with category/item allocations |
| Categories | Source scope grouping | Actual visible Service Master categories, saved category fallback, whole-category and individual-item assignment |
| Duplicate allocations | Complete-source pricing could not allocate a subset | Each item maps to one vendor; backend validates duplicate and existing live allocations under a quotation row lock |
| Unassigned items | No independent priced subset | Unselected items remain available; catalog reports reserved source item IDs |
| Margin basis | Whole-source import mandatory | Compute the full accepted quotation's customer discount/included-GST basis once, then use each vendor's selected saved eligible values |
| GST | Margin path copied customer GST and converted included customer tax to extra vendor tax | New orders default No GST; vendor Work Order GST is explicit and independent; existing saved Work Order tax restores on edit |
| Draft save | Existing atomic single-order pricing save | Reuse it in one outer atomic batch for separate vendor Drafts; retries use a batch UUID/fingerprint |
| Historical agreements | Existing locked issued agreements | Unchanged; no data migration or automatic conversion |

Eligibility uses the existing approved states: Accepted, Scheduled, In Progress, Completed and Converted. The issuing contractor must own the quotation and retain access to its connected customer and property. Catalog results exclude disconnected/cancelled customers, hidden/inaccessible properties and deleted/ineligible quotations.

Allocations are whole saved line items, preserving quantities and scope. They do not split a line's quantity or invent a separate pricing schema. Declined/withdrawn/cancelled offers release their allocations; active Drafts and issued/completed work remain reserved. Allocation edits within the wizard are possible before saving. Once saved, each Draft's party/source/item set stays pinned, while its margin, GST, terms and privacy preferences remain editable through the existing Draft editor.

Each allocated order stores its selected source snapshot and a private full-source snapshot. Only selected lines become vendor scope/PDF items. Full-source prices remain issuer-only; optional transparency continues to project only that order's selected lines.

## GST audit

The existing shared `quotations.pricing.calculate_pricing` engine already supports all requested modes. No tax formula was rewritten.

| Mode | Existing calculation | Work Order behaviour |
| --- | --- | --- |
| No GST (`NO_GST`) | No tax added | Default for new vendor agreements, irrespective of customer quotation GST |
| GST Exclusive (`GST_EXTRA`) | Tax = post-margin amount × percentage; added to payable | Explicit vendor choice and applicable entered percentage |
| GST Inclusive (`GST_INCLUDED`) | Tax = agreed amount × percentage ÷ (100 + percentage); payable unchanged | Explicit vendor choice and applicable entered percentage |

The customer's included GST is removed from the source eligible value before applying retained margin. That does not select or automatically charge Work Order GST. Reopening an existing Work Order restores its own saved tax settings; an omitted GST field on an API edit retains those settings.

Focused figures: source price 118 including customer GST at 18% → eligible basis 100 → 10% margin → vendor value 90. No GST pays 90; explicit exclusive 18% pays 106.20 with tax 16.20; explicit inclusive 18% pays 90 with included tax 13.73.

Browser multi-vendor example: first vendor subtotal 7,555.52 with explicit exclusive 18% gives tax 1,359.99 and payable **8,915.51**. Second vendor agreed amount 79.99 with explicit inclusive 5% gives included tax **3.81**, payable **79.99**. These are separate Drafts. Tax treatment uses readable labels in review, detail and the margin PDF.

## Exact files changed in this task

| File | Purpose |
| --- | --- |
| `backend/outsourcing/allocations.py` (new) | Permission-scoped catalog, dependency checks, reservations, idempotent atomic vendor Draft batch |
| `backend/outsourcing/margins.py` | Validated allocation source snapshots and independent Work Order GST; saved GST restoration |
| `backend/outsourcing/views.py` | Calculation-only preview for validated selected source items |
| `backend/outsourcing/urls.py` | Add catalog and allocation Draft routes |
| `backend/outsourcing/pdf.py` | Readable saved GST treatment labels |
| `backend/outsourcing/test_offer_wizard.py` (new) | Dependencies, permissions, multiple recipients, duplicate allocation, rollback, GST and restoration |
| `backend/outsourcing/test_margins.py` | Replace former automatic-customer-GST expectation with explicit vendor GST regression |
| `frontend/src/components/OfferWorkWizard.jsx` (new) | Customer/property/revision/vendor/category navigation, review and explicit batch save |
| `frontend/src/components/offer-work-wizard.css` (new) | Scoped responsive dialog, category cards and actions |
| `frontend/src/components/CreateSubcontractOffer.jsx` | Use wizard by default; retain existing scope-request flow |
| `frontend/src/components/WorkOrderPricingFields.jsx` | Reuse compact margin editor for selected lines and shared explicit GST controls |
| `frontend/src/components/WorkOrderPricingPanel.jsx` | Display saved GST treatment on existing vendor/detail view |
| `frontend/src/utils/workOrderOfferWizard.js` (new) | Dependency resets, category grouping and exclusive allocation selectors |
| `frontend/src/utils/workOrderOfferWizard.test.mjs` (new) | Dependency, allocation and GST restoration regressions |
| `frontend/src/utils/workOrderPricing.js` | Selected allocation payloads and saved GST state; preserve legacy pricing helpers |
| `backend/qa/work_order_offer_wizard_verification.py` (new) | Native Chromium multi-vendor wizard checks on isolated synthetic data |
| `backend/qa/work_order_margin_verification.py` | Adapt existing complete save/edit/PDF/share/accept regression to wizard navigation |
| `docs/previews/work-order-offer-wizard/` | Wizard screenshots at all requested widths and results JSON |
| `docs/previews/work-order-margins/` | Refreshed single-vendor regression screenshots/PDF/results |
| `docs/work-order-offer-wizard-gst-2026-10-10.md` | This report |

## Database/API compatibility

No database fields/models or migrations were introduced. Existing quotation records, accepted agreements and historical totals were not changed. `makemigrations --check --dry-run` reported **No changes detected**.

Additive routes:

- `GET /api/outsourcing/work-orders/offer-catalog/`: issuer-only connected customer/property/eligible quotation discovery; optional name/mobile search.
- `POST /api/outsourcing/work-orders/allocation-drafts/`: validates customer/property/quotation, connected recipients, unique available line items and pricing before creating separate Drafts atomically.

The pricing-preview route optionally accepts validated `quotation_item_ids`. It does not persist records. The margin payload now accepts explicit `gst_mode` and `gst_percentage`. Legacy pricing APIs retain their existing contracts. Existing complete-source margin orders remain supported; selected subsets can be persisted only through the allocation path or restored from their pinned allocation snapshot.

No new marketplace, pricing engine, discount schema or Work Order status was created.

## Verification evidence

| Check | Final result |
| --- | --- |
| `manage.py test outsourcing.test_offer_wizard outsourcing.test_margins outsourcing.test_pricing --noinput` | **22 passed**, 141.184 seconds |
| Wizard/margin/legacy pricing, quotation pricing and grouped Draft frontend suites | **19 passed** |
| Scoped oxlint on changed React/JS files | Passed, exit 0 |
| `npm run build` | Passed, 2,134 modules, final build 21.81 seconds |
| `manage.py makemigrations --check --dry-run` | No changes detected; existing local email-backend warning |
| Python compilation and scoped Git whitespace check | Passed |
| Multiple-vendor native Chromium workflow | **1 passed**, 69.858 seconds, 45 screenshots, five widths |
| Updated single-vendor save/edit/PDF/share/accept Chromium regression | **1 passed**, 35.804 seconds, 25 screenshots, five widths |

The multiple-vendor Chromium test captured **45 screenshots** across 360, 390, 430, 768 and 1440px with no page errors or horizontal page/dialog overflow. All browser mutations used isolated synthetic test records.

The single-vendor browser regression additionally verified mixed percentage/fixed margins, overall percentage/fixed margins, explicit Draft save/reopen/edit, injected failed-save recovery, PDF payable/privacy, confirmed issue, authenticated clipboard sharing and recipient acceptance. It recorded one create request and three explicit edit attempts (one intentionally failed, two successful). Final browser results have no page errors; there are no remaining failures in the completed checks.

Browser checks cover customer mobile search, property/revision dependencies, connected vendor selection, actual master categories, exclusive reassignment, preserved Back navigation, different margins/GST per vendor, no creation during Continue, exactly one batch save creating two Drafts, and allocated Draft margin/GST restoration. Backend tests cover invalid dependency IDs, receiving-contractor catalog isolation, existing reservations, idempotent retries and forced batch rollback.

Initial checks exposed and corrected explicit label associations, selecting the same preset customer unnecessarily resetting downstream selections, an obsolete auto-GST expectation and a string-format-only zero-tax assertion. Browser harness issues involving duplicate total locators and ORM access within Playwright's async context were corrected in the test scripts. An interrupted/live-server-unavailable browser attempt is not counted as a pass.

### Visual evidence

- [360px customer selection](previews/work-order-offer-wizard/customer-360.png)
- [390px work category allocation](previews/work-order-offer-wizard/categories-390.png)
- [430px review and explicit Draft save](previews/work-order-offer-wizard/review-430.png)
- [768px independent GST choices](previews/work-order-offer-wizard/gst-768.png)
- [1440px quotation selection](previews/work-order-offer-wizard/quotation-1440.png)
- [1440px reused compact margins](previews/work-order-offer-wizard/margins-1440.png)
- [360px separate saved vendor Drafts](previews/work-order-offer-wizard/saved-drafts-360.png)
- [Browser result JSON](previews/work-order-offer-wizard/results.json)
- [Single-vendor result JSON](previews/work-order-margins/results.json)
- [Refreshed vendor PDF](previews/work-order-margins/vendor-work-order.pdf)

Screenshots were visually inspected. Long margin/category steps scroll inside the dialog so footer actions remain reachable; the short Customer/GST/Review screens show their actions directly. The dialog uses native modal focus handling and labelled controls, 44px actions and existing design components/tokens. No unrelated global layout or mobile application changes were made.

## Remaining limits

- Whole line items are allocated; partial quantities/shared billing of one line across vendors is outside this task.
- Existing legacy scope-request and complete-source API paths remain compatible. Duplicate reservation protection applies to the new allocation endpoint; legacy APIs were not retroactively changed to reject historical/re-offer use cases.
- Allocation parties and selected item identities remain pinned once Drafts are saved, matching the existing source/party safeguards. Reallocation of saved Draft scope would require a separate explicitly designed release/reassignment operation.
- Real devices, production PostgreSQL concurrency, native WhatsApp/email delivery and full unrelated application suites were not represented as tested. Production row locking enforces serialized allocations; SQLite tests verify validation/transactions, not PostgreSQL lock contention.
- GST choices expose the existing supported engine; this task does not determine a vendor's tax registration or applicable statutory percentage.
- Open Platform publication and accepted-agreement amendments remain in the previously documented later phase. No deployment was performed.
