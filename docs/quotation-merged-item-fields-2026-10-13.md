# Quotation item fields and merged table layout

The Services & products desktop summary and Review & Finalize retain a continuous table. Room / Area and the selected surface share one cell. Service / Product Type, Description, Brand and No. of coats share one details cell, with brand and coats labeled. Category, Quantity, MOU, Rate and Amount remain separate columns; Review additionally retains Discount, Net and icon actions.

The merged details use the requested pipe format: `Enamel | Description` followed by `Brand: Asian Paints | No. of coats: 2`. The same compact grouping appears in mobile cards. These are format examples; actual item values remain unchanged.

The subsequent Step 3 alignment correction gives Discount a wider column with a minimum 64px value input, prevents Quantity from splitting mid-word, right-aligns Rate/Amount/Net, centers Quantity/MOU/Actions, and vertically aligns row content. Headers use readable title case. Both Sqft and Lumpsum were checked at 360, 390, 490, 768, 1024 and 1440px with `qa/step3_discount_check.py`; direct discount editing remains functional and the page does not overflow. Desktop/tablet checks also verify the input fits inside its table cell. Screenshots are in `qa/step3-discount/`.

Mobile cards and detail popups retain these values, including placeholders for empty optional fields. Surface values display names such as Walls without the inline “Surface Category:” prefix. Add/Edit Item retains all existing fields, choices, Add room, validation and save/delete actions. No API contracts, stored values or pricing calculations change in this update.

The layout uses the existing Bharath Apps color, spacing, typography and shared popup foundations. Desktop tables can scroll within their own region on narrower layouts; mobile values wrap within the cards.

Verification: frontend production build and four targeted pricing/scope tests pass. Actual builder components were exercised with isolated API fixtures at 360, 390, 490, 768 and 1440px. Add/Edit surface save/reopen retains surface, quantity and rate; Review displays the room and surface without page overflow. Additional merged-column assertions and final desktop/mobile screenshots are included in the existing QA scripts.

Evidence: `qa/lumpsum-surface-category/*-summary.png`, `qa/lumpsum-surface-category/*-add-item.png`, `qa/review-surface-room/*-review.png` and `qa/review-surface-room/*-details.png`. Scripts: `qa/lumpsum_surface_category_check.py` and `qa/review_surface_room_check.py`.

These browser checks prove component behavior and layout with fixtures, not live API persistence or every role. Full application regression remains deferred as requested.
