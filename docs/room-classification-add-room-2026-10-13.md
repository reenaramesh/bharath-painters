# Add Room classification — applied locally

Latest corrected workflow: **first select Interior, Exterior or Other; then select from only the rooms/areas created under that section.** The room selector and New Room action are disabled until a section is selected. Switching section clears the previous room and filters the list. New rooms save to the chosen Service Master section. The long explanation remains removed. Build and browser checks passed at 360, 390, 490, 768 and 1440px, including all three filtered lists, selection reset, room saving and new-room section persistence. Earlier details below describe historical versions.

Add Room now requires the contractor to choose **Interior, Exterior or Others**. Selecting Utility from an Interior master does not override the contractor's Exterior choice for this property. Room masters are grouped and labelled in **Services & Rates → Rooms / Areas**, with matching classification controls and filters.

New room types created from Add Room are automatically saved to the existing Service Master endpoint under the chosen classification. Existing named masters are reused. Room names, sections, measurement versions, surface measurements and deductions are preserved. Changing a room's category does not reclassify its already saved surfaces.

The room choice supplies the starting classification for surface measurement. The surface-area control appears only after a room is opened, allowing mixed Interior/Exterior surfaces where needed. Others is a room/master grouping; the existing measured painting classifications stay Interior and Exterior.

## Applied files

- `frontend/src/pages/MeasurementCalculator.jsx`: Add Room choice, grouped room selector, automatic master creation, saved payload and surface default.
- `frontend/src/pages/MasterServices.jsx`: room classification entry, filters and mobile/desktop labels.
- `frontend/src/utils/roomClassification.js`: contractor override and legacy-default resolution; corresponding focused tests.
- `backend/quotations/models.py`: `Area.painting_area` and `PropertyRoom.painting_area`.
- `backend/quotations/migrations/0117_room_painting_area.py`: two additive fields; no historical surface-data rewrite. Existing masters default to Others; existing property-room choices remain blank for compatibility.

Local Django migration completed. Django also applied its required pending `0116_quotation_combined_discounts` dependency. The local backend was restarted to load the new model fields. No deployment was performed.

## Verification

- Frontend build passed; targeted Oxlint found no issues.
- `makemigrations --check --dry-run quotations`: no missing migrations.
- Focused classification tests passed.
- Actual local serializer/database persistence checks passed: master default, property-room override, changing to Interior/Others, invalid choice rejection, unchanged saved surface classification/net area, and preserved section. All synthetic persistence-check records were rolled back.
- Browser checks cover **360, 390, 490, 768 and 1440px**: Add Room category choices, Utility override and saved payload, measurement default, master groups and page overflow. The 390px case also checks automatic master creation and reuse of its returned ID in the saved property room.
- Browser fixtures use real components and in-memory API responses; no live customer records are mutated by browser checks.

Screenshots: [390px Add Room](../qa/room-classification/390-add-room.png), [390px Utility Exterior measurements](../qa/room-classification/390-utility-exterior.png), [1440px room master](../qa/room-classification/1440-room-master.png).

Full authenticated application regression testing remains deferred. Physical-device keyboard behavior and full quotation/PDF/customer workflows were not rerun for this focused room change.
