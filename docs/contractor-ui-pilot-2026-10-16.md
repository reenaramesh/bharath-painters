# Contractor UI pilot — people screens

This is the first reviewable batch of the contractor-portal rollout. The approved reference is the existing home dashboard. The remaining contractor modules are listed in the rollout plan and are not being claimed as redesigned yet.

## Implemented

- Customers list: dashboard-style module identity, recognizable Users icon, labeled Phone contacts/Import file/Add customer controls, quieter status tabs, consistent search/filter surface, visible full names and native detail links. Alphabet jumps, request tabs, activation actions, call/WhatsApp and all existing handlers remain.
- Customer details: one cohesive identity panel instead of nested headers, consistent spacing and contact actions. Saved and connected customer paths remain distinct. Properties, quotations, payment history, approvals and follow-ups retain their existing behavior.
- Customer add/edit/import forms: consistent native dialog presentation, visible labels, focus containment/restoration and keyboard Escape behavior. The existing dirty-form confirmation remains active. Save requests and validation payloads are unchanged; the quotation-themed add-customer branch keeps its original popup.
- Painters: shared module header and Paintbrush icon, retaining the compact contractor-table list, private contact model, Add Painter and detail workflow established in the previous task.
- Contractor Network: shared module header and Handshake icon, consistent find/profile dialog headings. Contractor/request/history tables, search/location controls, approval actions and work-order links remain.

The dashboard itself, backend APIs, permissions and business data were not changed. Existing uncommitted edits were retained. Nothing was committed, pushed or deployed.

## Files in this pilot

- New `frontend/src/components/ContractorModuleHeader.jsx`: composes the existing PageHeader with a consistent module icon.
- New `frontend/src/components/ContractorDialog.jsx`: native modal focus and shared form presentation.
- New `frontend/src/styles/contractor-people-ui.css`: scoped people-screen styles using existing --bp-* and --app-* tokens.
- `frontend/src/pages/Customers.jsx`, `CustomerDetail.jsx`, `PainterContacts.jsx`, `PainterContactDetail.jsx`, `ContractorNetwork.jsx`: pilot presentation and accessible name links.
- `frontend/src/components/CustomerConnectionFlow.jsx`, `CustomerForm.jsx`, `ContractorNetworkProfile.jsx`: dialog presentation and headings.
- New `qa/contractor_people_ui_check.py`: real rendered components with isolated API fixtures; no writes to business data.
- New `docs/plans/2026-10-16-contractor-ui-rollout.md`: inventory, rollout and review checkpoint.

## Validation

The complete pilot browser check passed on six list/detail screens at five widths, with no page overflow or runtime errors. Additional checks passed for native form Escape/focus restoration, retaining rejected submissions, unchanged customer-create payload, dirty-form cancel/confirm, import/edit/search and contractor find/profile dialogs. A layout regression assertion catches clipped header labels. The small modal was tested to fit its content at all five widths.

Seventeen relevant frontend tests passed for customer activation, popup protection, private painter navigation, theme handling, workspace lists, shared-text parsing and service-worker POST handling. Targeted lint and production build passed. Existing private-painter and share-contact Playwright checks both passed after the new headers/forms were introduced.

An axe-core 4.10.3 scan with WCAG 2A/2AA/2.1AA tags passed on the Customers, Painters and Contractor Network list content at 390px with zero violations. It found low-contrast customer helper text and table headings during development; both were darkened and the scan rerun. This is a scoped automated scan, not a claim of complete WCAG compliance or a screen-reader audit.

Static code review reported no high or medium regressions. Native dialog changes were verified against the existing dirty-form guard; accepting or declining its confirmation behaves as before.

Screenshots are in `qa/contractor-people-ui/before/` and `after/`. The mobile and desktop images were visually inspected; fixes included narrow action-button clipping, duplicate detail headers and an oversized add-customer dialog. Browser API responses are fixtures, so screenshots do not prove backend permissions. No backend code changed in this UI pilot. Physical Android keyboard/screen-reader testing is still separate from the automated browser checks.

## Review on the local preview

Open `http://localhost:4173/customers`, `/painter-contacts` or `/contractor-network` on the USB-connected phone. Refresh first. Review list readability, module icons and the Add customer form. Then use a saved customer to check its detail page. The next batch is Properties, Measurements and Quotations once this design direction has been reviewed.
