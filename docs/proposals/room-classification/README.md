# Contractor-controlled room classification — prepared update

Status: **Applied locally after the user requested the Add Room update.** This patch is the original proposal; the final implementation additionally saves new room types automatically in Services & Rates. See [the completion report](../../room-classification-add-room-2026-10-13.md).

## Resulting behavior

- Add Room asks for **Interior / Exterior / Others**. The contractor selects the category for this property's room and can override the master default. Utility and Balcony are not assigned by their names.
- Existing room masters appear under Interior, Exterior and Others in the selector. Adding a custom room with Save for Future uses the existing Service Master room endpoint and saves its selected classification.
- **Services & Rates → Rooms / Areas** gains classification controls when creating/editing a room type, classification filters, and labels on desktop and mobile lists.
- The saved property-room choice supplies the default for new surface measurements. It does not rewrite already measured surfaces. A room can retain both Interior and Exterior surfaces where needed.
- **Others** is a room/master grouping for miscellaneous areas. Saved painting surfaces still use the established Interior/Exterior measurement classifications, which are separately selectable during measurement.

## Proposed schema additions

1. `Area.painting_area`: Interior/Exterior/Others, default Others. Existing master records remain unassigned to a specific painting area instead of guessing Utility/Balcony categories.
2. `PropertyRoom.painting_area`: Interior/Exterior/Others, optional for existing records. Legacy records are left blank; display/default resolution reads their saved surface classifications and master defaults without rewriting their data.

The existing `PropertyRoom.section` field remains intact, including custom floor/section labels. Names, foreign keys, measurement records/versions, dimensions, deductions and existing surface `work_area` values are retained. No automatic classification by room name and no duplicated master records are introduced.

The proposed `0117_room_painting_area` migration only adds those two fields, depends on existing `0116_quotation_combined_discounts`, and contains no data migration. Reversing it would remove newly saved room-category choices; it would leave existing surface measurements intact. Existing `fields = '__all__'` serializers expose the fields without creating endpoints. Older clients can continue omitting the new fields.

## Files in the patch

- `backend/quotations/models.py`: add room-instance and master classification fields.
- `backend/quotations/migrations/0117_room_painting_area.py`: additive migration.
- `frontend/src/utils/roomClassification.js`: override/default/legacy classification resolution.
- `frontend/src/pages/MeasurementCalculator.jsx`: Add Room category, master grouping, save payload and measurement default.
- `frontend/src/pages/MasterServices.jsx`: room classification entry/filter/list controls.

[Full proposed patch](implementation.patch)

## Checks performed

- `git apply --check docs/proposals/room-classification/implementation.patch`: passed against the current working tree.
- Proposed backend model and migration Python syntax: passed.
- Oxc JSX compilation for both proposed React pages: passed.
- Seven classification checks: passed, covering a contractor's Utility override, master defaults, existing single-classification measurements, mixed measurements and Others.

These are proposal checks. The patch has not been applied, the migration has not run, and browser/render/API/database testing of this change has not been claimed. Existing application work has been preserved.

## Approval requirement

The user's supplied measurement-to-Sqft specification states: **“If a backend or database change is essential, explain the issue and obtain approval before applying it.”** A durable room classification and categorized Service Master require these fields; temporary local storage or overloading the existing section/name/sort-order fields would not provide the requested integrated behavior. Approval is required to apply the prepared patch and migration, then run essential verification. Full application regression testing remains deferred.
