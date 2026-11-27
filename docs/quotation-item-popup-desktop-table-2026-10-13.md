# Quotation popup, desktop table and heading refinement

- Interior Work item popup: replaced the compressed pricing table with labeled Work details, Quantity & rate, and Discount & amount sections. Preserved service/product/brand, room, coats/primer coats, description, measurement quantity restrictions, unit choices, pricing callbacks and icon-only actions.
- Services & Products: desktop widths from 1024px use a read-only table with a View icon. Mobile/tablet retain cards. Tables use contained horizontal scrolling so every field and action remains available. Measured assignments also keep aligned desktop columns from 1024px.
- Headings: strengthened Bharath blue accents on quotation page, service, pricing and popup headers.
- Create Paint Areas: removed the duplicated Remaining surface areas card and its instruction/available/selected/remaining/room summary. Retained compact surface checkboxes and the existing room selection and calculation logic.

Files: `QuotationPricingRows.jsx`, `quotation-pricing-rows.css`, `QuotationWorkItemSummary.jsx`, `quotation-work-item-summary.css`, `QuotationLineItemPopup.jsx`, `quotation-line-item-popup.css`, `GroupedQuotationWorkspace.jsx`, `grouped-quotation.css`, and `pages/quotation-ui.css` under `frontend/src`.

UI checks: fixture browser at 360, 390, 430, 490, 768, 1024 and 1440px; desktop table/mobile-card visibility, View popup, preserved surface checkbox, removed duplicate text, measured quantity locking, rate editing and page overflow. Evidence: `qa/quotation-popup-table/`. Focused pricing and discount tests and production build passed. Full authenticated application regression remains deferred.
