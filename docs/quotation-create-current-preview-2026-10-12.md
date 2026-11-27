# Fresh Create Quotation preview — 12 October 2026

Inspected `http://localhost:5173/quotations/new` using the running frontend and a native Chromium browser with an isolated Django test backend. No connected Browser session was available; these captures use temporary sample records, not the user's signed-in session or saved production data.

## Preview

[Open the screenshot gallery](previews/quotation-create-current/index.html). Choose the screen and viewport to review the empty Create form, selected measurements, grouped workspace, Create Paint Areas popup, assigned scope, pricing/review and the mobile line-item popup.

- [Fresh empty form, 390px](previews/quotation-create-current/start-390.png)
- [Mobile line-item popup, 390px](previews/quotation-create-current/mobile-popup-390.png)
- [Desktop pricing/review, 1440px](previews/quotation-create-current/pricing-review-1440.png)

## Results

- Fresh Create has no customer or property selected.
- Walls are initially unchecked when opening Create Paint Areas.
- Customer → Property → Measurement version 3 → two-room grouping → materials/coats → Pricing → read-only Review completed successfully.
- Example: 670 sqft × ₹10 = ₹6,700; line discount 10% gives ₹6,030; overall discount 5% then GST 18% gives ₹6,759.63. Review and mobile popup values matched their respective line/quotation totals.
- The mobile popup worked at 360, 390 and 430px. Desktop/tablet and the creation stages were captured at 768 and 1440px as well.
- 33 fresh app screenshots captured; representative images at all five widths inspected. No document or popup horizontal overflow, browser page errors or API failures in the tested flow.
- Native Create preview scenario passed (24.402s). Continue, assigning paint areas and closing the popup performed zero quotation/master/Draft API writes; the isolated database still contained zero quotations.
- The screenshot gallery's image loading, screen/viewport selection and mobile width checks passed. Both phone and desktop captures fit within the gallery on a 390px screen.
- The initial capture script timed out locating the existing Unit label; its locator was adjusted to the observed form markup. The corrected flow passed. Application code was unchanged.

## Remaining finding and scope

The existing floating quick-action + overlaps the right edge of the Property selector on the mobile initial form. It is hidden behind the native popup, so it does not cover popup controls. This inspection did not alter its placement or other application UI.

Save/Send, PDF generation, physical-device keyboard behaviour and the user's actual signed-in data were not tested in this read-only preview run. Prior repair verification reports remain separate evidence for saved Draft workflows.

Artifacts only: `backend/qa/quotation_create_preview.py`, this report, `docs/previews/quotation-create-current/index.html`, screenshots and `results.json`. Log: `docs/previews/quotation-create-current-browser.log`. No application code changes, deployment or push.
