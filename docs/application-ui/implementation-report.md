# Bharath Apps — application UI update

The application-wide presentation pass is implemented. Open the isolated interactive preview at http://127.0.0.1:5173/ui-preview.html. It is included as a separate production build entry and uses sample data with no API requests. Nothing has been deployed.

## Screens and components

The inventory covers 90 page files and the shared flat component directory. Shared presentation classes now cover page/section headings, controls, table styling and action icons throughout Contractor, Customer, Employee, Admin, Support and public/account screens. Wrapper pages inherit their rendered component styles. The separate `mobile/` application and backend are outside this change.

The complete per-screen route and control inventory is in [screens.md](screens.md); [coverage.json](coverage.json) records component coverage as well. The current directory contains 88 flat components, including painting-material components added independently while this pass was underway.

The responsive visual matrix exercises these actual components, with isolated API fixtures: Contractor Dashboard, Customers, Properties, Customer Detail, Tasks, Contractor Network, Invoices, Master Services, Contractor Settings, Customer Dashboard, Employee Dashboard, Admin Dashboard, Support Workspace, Login, Register and Forgot Password. Quotation checks additionally exercise Lumpsum Add/Edit Item, saved surface selection, Review & Finalize, Sqft painting surface multi-selection and saving/reopening assignments.

## Changes

- Consistent page gutters, header spacing, section-card padding, form gaps, field padding and readable placeholders. Mobile headings align left and actions reflow within the available width.
- Highlighted headers and shared button styles respect current theme colors; Support now also receives the existing user theme. Heading colors remain readable on dark cards.
- Action icons use 20px and navigation icons 24px. Familiar icon actions retain their accessible labels/tooltips and handlers, with 44px targets. Responsive hidden controls keep their visibility behavior.
- Tables retain every column and action. Shared table headers use readable case; numeric cells and action groups retain appropriate alignment. Specialized quotation layouts and contained table scrolling remain in their owning components.
- Search fields no longer receive duplicate inner borders. Tablet navigation reserves space for search, language selection, notifications and the profile menu; descriptive profile text and breadcrumbs appear on larger screens and remain available through existing page headings/profile menus.
- Shared page and section descriptions, field help text and metric hints now render where callers already provide them. Button implementations share one component. Dialog headings have unique accessible IDs; the shared bottom sheet's missing closing wrapper was corrected.
- The preview includes dashboards, searchable/filterable lists with pagination, detail panels, forms, validation, popups, quotation examples and feedback states. Preview changes stay in local React state.

## Evidence and checks

Checked widths: **360, 390, 430, 490, 768, 1024 and 1440px**. The actual-screen matrix captures 16 screens at each width, verifies runtime rendering, viewport containment and top-bar search spacing. Kannada and Telugu examples check longer translated copy at 390px. Selected screenshots were visually inspected, including mobile forms, Properties, desktop Customers, tablet Master Services and public Login.

Screenshots:

- Interactive sample screens: `qa/application-ui/`.
- Actual application components: `qa/application-ui-live/`.
- Quotation and painting popups: `qa/lumpsum-surface-category/` and `qa/painting-items/`.

The preview checks cover search/filtering, pagination, validation, local save, role switching, theme switching, popup focus entry/trapping/restoration, Escape dismissal and error recovery. They also assert zero API requests and no browser runtime errors.

Production build passes and includes `dist/ui-preview.html`. Frontend lint exits successfully with existing warnings in other components/tests. The targeted quotation, draft recovery, pricing, room-classification and painting tests pass: **18 tests**, including preservation of primer/putty material metadata.

## Preservation and limits

The presentation transformer compares syntax trees while ignoring only className attributes; it does not rewrite handlers, IDs, values, validation, API requests or permission conditions. Its initial comparison passed for all 176 originally recorded page/component files.

The final strict comparison records **174 matching files and four differences** in [verification.json](verification.json). These are independently added/refined painting master/material components and their integration in Painting Item/Grouped Workspace. Their current code was preserved rather than reverting it or replacing the original baseline. Current targeted material/quotation tests and painting popup checks pass. The strict comparison intentionally continues to flag those differences.

Browser checks use fixtures and prove presentation/component behavior; they do not prove live API persistence or every permission/backend path. Every screen is listed in the static coverage inventory, but only the named representative screens and quotation states received browser verification. Full application regression remains deferred as requested.
