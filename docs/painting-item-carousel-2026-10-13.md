# Painting item selectors

Add/Edit Painting Item now uses a horizontal checkbox carousel for measured Surface Categories. Previous/next buttons, swipe/scroll and native keyboard-operable checkboxes keep every eligible category reachable. Multiple categories use the existing saved `surfaces` array; the primary `surface` field remains compatible. Item names include every selected category. Saved measured quantities are summed once and existing assignment conflict checks remain active.

Painting Area uses matching horizontal cards with native radios. Interior and Exterior remain mutually exclusive per item. Switching area clears incompatible surface/room selections; changing surfaces clears room selections so the user chooses the new measured scope explicitly. Previously saved legacy assignments retain their saved scope.

The popup uses existing Bharath Apps tokens and controls, with visible selected/focus styles and reduced-motion-aware scrolling.

Verification: three targeted calculation/assignment tests pass, including combined Walls + Ceiling, restoration and overlap prevention. `qa/painting_item_check.py --popup-only` exercises real components with isolated fixtures at 360, 390, 430, 490, 768 and 1440px: combined area 450 sqft, category deselection, save/reopen, area separation, pricing, assignment protection, delete and no page overflow. Screenshots: `qa/painting-items/*-add-popup.png` and `*-items.png`. Production build passes.

The broader existing QA script timed out while looking for a Painting Area dropdown in the separate Measurement Calculator fixture. That screen is outside this update; popup-only checks pass. Full application regression and live API persistence checks remain deferred.
