# Single property measurement sheet

User clarification: Interior and Exterior are classifications within one property measurement output. A basement can be Interior and its ceiling must remain on the same sheet as all other measured areas.

The calculator now displays all saved surfaces for the current room regardless of the classification selected for new entries. Property category totals combine Interior and Exterior values. The quotation measurement overview uses one table for walls, ceilings, doors, windows and other measured surfaces, with one shared room list. Legacy unassigned exterior surfaces appear once, avoiding duplicated totals when the quotation has a virtual Exterior room. Painting item scope selection still uses the saved work_area independently.

The PDF already uses one all-room summary. A regression covers an Exterior property with an Interior basement ceiling and Exterior walls in that same summary. Long measurement documents may naturally continue across physical PDF pages; there is no split by Interior/Exterior.

Verification: 17 targeted Node tests, targeted oxlint and Vite production build passed. Five PDF layout tests passed, including the basement/exterior summary case. Native Python Playwright `qa/single_measurement_sheet_check.py` passed at 360, 390, 430, 768 and 1440px, verifying all-room output, the ceiling and mixed classifications in room details, preserved visibility when changing the new-entry label, one quotation table and no page overflow. Screenshots are in `qa/single-measurement-sheet`; desktop and mobile images inspected. Browser checks use synthetic component fixtures; PDF tests use an isolated test database.
