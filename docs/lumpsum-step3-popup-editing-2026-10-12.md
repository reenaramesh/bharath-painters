# Lump-sum quotation Step 3 review

Reviewed builder steps, work-item summary, specification editor, pricing rows, discount/GST controls, pricing calculations, draft persistence and popup protection.

## Corrected behavior

Step 3 passes `popupOnly` for lump-sum quotations. Its desktop/tablet review has values instead of quantity, unit, rate and discount controls. Edit pricing opens the existing item popup; phone cards also open that popup. Specification editing remains in its existing editor. Pricing popups use labeled fields at every width instead of squeezing eleven columns into a 640px dialog. Action labels distinguish pricing from specifications.

Quotation-level notes, discounts, GST and document details remain outside the item table. Existing quantity restrictions for calculated/fixed items, line discount modes, totals, update handlers and draft API behavior are preserved.

## Verification

- Regression first failed because the desktop review contained three inputs; passed after the change.
- 23 targeted tests passed: pricing popup, totals/rounding/discounts/GST, retained-item validation, draft saving, restored quotation behavior and input protection.
- Production build passed. Repository lint encountered a syntax error reported at `components/ui/BottomSheet.jsx:75`; this task did not modify that file. Targeted pricing component lint completed without diagnostics.
- Python Playwright uses an isolated fixture mounted with the existing component and providers. Checks cover read-only review, popup rate changes, closing, and page overflow at 360, 390, 430, 768 and 1440px. Screenshots are under `qa/lumpsum-popup/`. These checks do not establish authenticated API or role behavior.

## Remaining deeper-design work

- The specification and pricing editors are separate popup flows; consider one grouped editor in the broader design pass, preserving all service and pricing fields.
- The desktop review remains dense with eleven columns. Validate realistic long data and the available width within the actual dashboard sidebar before changing its column structure.
- Shared popup accessibility findings from the earlier plan remain separate from this focused correction.
- Full authenticated create, reopen, Save Draft and Save & Send flows, device keyboard behavior, and permission differences were not exercised in the browser. Existing targeted tests cover the underlying draft and calculation logic.
