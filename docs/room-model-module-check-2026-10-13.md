# Room model and module update check

The current model has `painting_area` on Area and PropertyRoom. Migration 0117 is applied locally, and Django reports no missing migrations. The running frontend serves Select Section and its dependent room list, without the old explanation.

The actual local data explains the empty sections: all 39 existing room masters have `painting_area=OTHER`; 153 historical property rooms have blank category fields. Of the masters, 38 are contractor-owned and one is admin-owned. Existing values were retained by the additive migration rather than classifying Utility/Balcony automatically.

Services & Rates → Rooms / Areas now exposes a **Section** selector beside each entry on desktop and mobile. Existing editable entries can be assigned directly to Interior, Exterior or Other through the existing Area PATCH endpoint. The list updates after the server response. Failed saves retain the previous section. Shared entries stay disabled unless the user's existing permissions allow editing them. Names, room IDs, saved measurements and deductions are not rewritten.

No existing catalog record was automatically reassigned during this check. Contractors must choose the intended sections for their existing editable entries; that choice supplies the filtered Add Room options.

Verification: frontend build passed in 15.23s; targeted Oxlint passed; rollback-only serializer/database persistence checks passed. Browser fixture checks at 360, 390, 490, 768 and 1440px passed, including direct master reassignment, appearance in the matching section and disabled shared controls. Full authenticated application regression testing remains deferred. No deployment was performed.

Files: `frontend/src/pages/MasterServices.jsx`, isolated `frontend/src/preview/paintingItemAudit.mjs`, and `qa/add_room_classification_check.py`.
