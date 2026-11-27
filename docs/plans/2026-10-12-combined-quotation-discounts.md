# Combined quotation discounts

Approved calculation: line percentage/fixed discounts first, overall percentage/fixed discount on remaining subtotal next, then existing GST rules.

1. Add explicit BOTH mode to existing discount_mode choices (metadata-only AlterField migration, no data changes). Preserve OVERALL and LINE meanings and existing server default. Default new web-builder quotes to BOTH; preserve existing/recovered Draft mode.
2. Extend shared frontend/backend pricing and line-discount helpers without a new engine. Keep atomic save and API totals fields unchanged. Test caps, rounding and all GST modes.
3. Enable pricing-row controls and overall summary together in BOTH mode. Keep 64px type selector, one set of inline line controls, and read-only review. Extend existing read-only line summary and PDF breakdown. Preserve old documents.
4. Correct Work Order source snapshot allocation for combined quotes using existing proportional cents allocation on amounts remaining after line discounts. Keep recipient pricing/privacy independent.
5. Verify API create/reopen/atomic save, failed-save rollback, old modes/history, PDF and source snapshot; frontend utility/component tests and browser UI at 360/390/430/768/1440. Do not apply migrations to local saved data or deploy. Remain on main.
