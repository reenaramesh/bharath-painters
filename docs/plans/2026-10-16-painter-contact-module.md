# Standalone painter contact module

User refinement: Provide an individual Painters module like Customers. All contacts saved with Painter selected belong in the contractor's private painter list.

Use the existing PainterContact table and API; no new models or migration. Add /painter-contacts, a contractor-only navigation item, searchable responsive list, manual Add Painter form using the same explicit-save endpoint, call/view links and existing contact detail. Move the saved-contact section out of the employee directory. Point contact detail navigation back to this module. Keep existing detail URLs compatible.

Duplicate scope is this owner's PainterContact list. A global registered PainterProfile alone is not a saved contact; first save creates an owned unverified reference to the profile, without creating an account, verification or employment.

UI: Match Customers' existing page header, surface styles, spacing and font. Single-column cards at 360px, wrapping names and remarks, labeled search, native form controls and announced errors. Existing employee/admin directory remains intact.

- [x] Run failing navigation and scoped-import tests.
- [x] Implement separate list, form, route, menu and detail back link; remove employee-page contact section.
- [x] Correct duplicate scope and rerun backend regression tests.
- [x] Exercise module list/search/add/duplicate/error/detail links and role access in Playwright at 360/390/430/768/1440px; inspect screenshots.
- [x] Run build/lint, rebuild local phone preview with /api, update report. Do not push or deploy.

Latest user steering: Match the contractor list's desktop/mobile details. Reused ContractorNetwork compact table CSS, mobile column/action placement, shared contact links and profile panel styles. Fixed the shared link helper to preserve explicit international prefixes, verified with a failing-then-passing Norwegian mobile case.
