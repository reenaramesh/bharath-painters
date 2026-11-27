# Manual customer selection for new quotations ? 12 October 2026

Fresh quotation creation starts with empty Customer and Property fields, including links containing customer/property IDs. The contractor must choose the customer and then an accessible property. Recent-customer suggestions remain optional controls; displaying a suggestion does not select it. Continue still validates that a customer is selected. Saved Draft source fields remain read-only, and manually selected customer/property values in unsaved work still restore after refresh.

Application change: `frontend/src/pages/QuotationBuilder.jsx` removes the effect that selected customer/property from URL parameters. No APIs, models, calculation rules or recovery formats changed. Existing unsaved work was not deleted. Work is on `main`; no feature branch, commit, push or deployment was created for this change.

QA changes: `backend/qa/quotation_customer_selection_verification.py` provides isolated fresh-route, validation, manual selection, refresh, Edit Draft and responsive verification. `backend/qa/lumpsum_fields_verification.py` now selects its customer and property explicitly when testing Create. Tests/QA artifacts remain separate from application files.

Verification: baseline browser check reproduced the unwanted default (`Grouped Customer` instead of empty). After the correction, the browser check passed in 38.143 seconds, with screenshots at 360, 390, 430, 768 and 1440px and no page errors or horizontal overflow. Twelve existing frontend restoration/recovery tests passed. Focused lint and whitespace checks passed. Frontend build passed in 14.06 seconds. No backend suite was rerun because backend code was unchanged.

Evidence: `docs/previews/quotation-customer-selection/results.json`, screenshots in the same directory, and `docs/previews/quotation-customer-selection-{baseline,browser,build}.log`.

Checkpoint before editing: `refs/checkpoints/quotation-customer-selection-2026-10-12` (`03fcd51edde04424c633cb412020fa3f22777634`). Older browser audits that relied on customer/property URL preselection need explicit selection steps before reuse; they were not all rerun in this focused task.
