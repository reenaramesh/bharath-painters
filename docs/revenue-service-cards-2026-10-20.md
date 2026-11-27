# Revenue chart and compact service cards

Updated the existing `frontend` application.

- The contractor dashboard has a compact **Revenue & payments** card with twelve monthly collection bars, yearly collected total, advance/invoice breakdown, accessible month values, error recovery and the existing Payment register link. It reads the existing annual revenue API; there are no backend changes. Receipt sums use integer paise and the backend's Asia/Kolkata timezone.
- **Built for service teams / Service categories** is a shared illustrated card gallery on the dashboard and Service Master. Master gallery selection opens category entries using the existing search; View all clears filters. CRUD, import/export, ordering, defaults and permission behavior remain available.
- Service Master sections use compact desktop navigation cards. Company profile and account details sit in adjacent cards. Dashboard balance cards use two columns on smaller screens to reduce vertical space.
- Placeholder hints are 11px on phones and 12px on larger screens. Entered values, labels, contrast and touch control sizes are retained.

Implementation: `DashboardRevenueChart.jsx` and its CSS, `monthlyCollections.js`, `ServiceCategoryGallery.jsx` and its CSS/constants, `ContractorDashboard.jsx`, `MasterServices.jsx`, their page styles and `reference-theme.css`.

All 304 frontend tests passed, including receipt aggregation, chart/retry, gallery and navigation checks. Frontend contract typecheck, scoped lint and production build passed. Responsive browser results are recorded in `output/revenue-service-browser.log` and `output/revenue-service-cards/browser-result.json`.

The real-API browser journey verified a recorded ₹100 receipt in the chart, twelve month values, category selection/reset, placeholder sizes and zero page overflow at 360, 390, 430, 768 and 1440 pixels. It reported no JavaScript errors or API responses of 400 or higher. The check caught the existing revenue endpoint's numeric Decimal serialization; chart formatting now normalizes those numeric totals before using the shared currency formatter, with regression coverage. Final mobile catalogue headers place actions on their own row to keep long labels readable.

The supplied authenticated dashboard screenshot remains the visual reference; direct access to the hosted dashboard was unavailable in the earlier check. No deployment or separate mobile application was changed.
