# Measurements layout alignment

The contractor Measurements overview and room detail pages now use one responsive header with the heading and actions aligned left. The duplicate room headers in the supplied screenshot were caused by shared `.bp-ui-page-header` styles overriding the mobile and desktop visibility rules.

`frontend/src/pages/MeasurementCalculator.jsx` replaces the duplicate headers, places the painting-area totals after the header, removes the submit explanation, and groups Submit to customer, View PDF and New quotation together. Total area, surface and deduction counts remain in the header. The room view retains Change Room, Create quotation, all three measurement tabs, and the existing handlers. Mobile saved surfaces have readable names and a separate edit/delete action row; the bottom Save Area button spans the available width. Dialog close and surface edit/delete icons have accessible names.

`frontend/src/pages/quotation-measurement.css` scopes header, summary and surface-row alignment to Measurements. Mobile tabs have icons above single-line labels, the Other surfaces dropdown uses the full row, and the desktop surface-search icon has reserved input space. Calculation logic, API calls, permissions and data payloads are unchanged.

Verification completed:

- `npm.cmd run build`: passed.
- `npm.cmd run lint`: passed with existing repository warnings.
- `node --test src/utils/measurementRoomTable.test.mjs src/utils/paintingItems.test.mjs src/utils/roomClassification.test.mjs`: all 11 tests passed.
- `backend/.qa-venv/Scripts/python.exe qa/measurement_layout_check.py`: passed at 360, 390, 430, 768, 1440 and 1920px. Confirms one visible header, left-aligned submit action, single-line tab labels, no horizontal overflow, preserved totals, room and deduction dialogs, surface-entry controls, failed submission recovery, successful submission status and disabled submission without surfaces. The duplicate room-header assertion failed before the implementation.
- `backend/.qa-venv/Scripts/python.exe qa/add_room_classification_check.py`: passed at 360, 390, 490, 768 and 1440px. Checks room creation, filtered section choices and classification behavior with fixtures.
- Scoped `git diff --check`: passed.

Screenshots were inspected and compared with the supplied screenshot for the duplicated headers and alignment. Representative final views:

- [Desktop overview](../qa/measurement-layout/1440-overview.png)
- [Desktop room](../qa/measurement-layout/1440-room.png)
- [Mobile overview](../qa/measurement-layout/390-overview.png)
- [Mobile room](../qa/measurement-layout/360-room.png)
- [Mobile surface editor](../qa/measurement-layout/390-surface-editor.png)

Browser checks use the real React screen and shared application styles with isolated fixture data. They do not submit a customer's live measurement record or verify backend permissions. No backend changes were required.
