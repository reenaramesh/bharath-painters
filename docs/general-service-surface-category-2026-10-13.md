# General service surface category

Add/Edit General Service now includes **Surface Category** after Service / Product Category. Options come from the selected measurement's existing surface categories, including named Texture Walls where measured, plus Other. General / Not surface-specific remains available for services that do not apply to a surface.

The field uses the existing service `surface` value and quotation `specification_details.surface`; saved drafts restore it through the existing adapter. Quantity, unit, rate and pricing calculations remain unchanged. There are no backend/schema changes.

Files: `frontend/src/components/GroupedQuotationWorkspace.jsx`, scoped `frontend/src/components/grouped-quotation.css`, and `qa/general_service_surface_check.py`. The general-service totals block now scrolls with the form instead of overlapping Quantity on mobile.

Verification: targeted Oxlint passed; frontend build passed; actual utility payload/draft round trip retained Walls. Browser fixtures at 360, 390, 490, 768 and 1440px passed for choices, saving, edit retention, unchanged quantity/rate, page overflow and no page JavaScript errors. [390px popup](../qa/general-service-surface/390-popup.png). Browser fixtures block live writes; full application regression testing remains deferred.
