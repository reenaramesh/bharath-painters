# Schedule quotation work-step tracking

**Approved design:** Separate statuses for work steps inside every quotation line, with one contractor-private line note. Add an expandable section inside Work schedules → View details. Customers see read-only service scope and progress; existing painter/employee access is unchanged.

**Workspace:** Extend the current working copy because the required customer, quotation and schedule changes are uncommitted here. Preserve those changes; no checkout, commit, push or deployment. All verification writes use disposable data.

**Storage/API:** One additive jobs migration creates schedule-line progress with nullable quotation-item link, saved fallback scope snapshot, JSON work steps, private note, editor/time and integer version. Unique schedule/item constraint. GET and PATCH work-items endpoints reuse existing schedule access; only owning contractor can update. PATCH validates item ownership, steps, note and version under quotation→schedule locks. Deleted quotation lines retain read-only history. No financial changes or automatic parent completion.

**UI brief/tokens:** Existing app typography, purple #5541ef accent, lavender #f5f3ff, slate #172033 text, white surface, 4/8/12/16/24px spacing, 12px radius. Native disclosure, labelled controls, 44px targets. Full-width work section below the existing detail cards; desktop step rows/mobile stacked controls. Show completed/total steps, retry states and unsaved draft retention on disclosure close. No invented default steps; contractor adds applicable steps or uses suggestions.

- [x] Backend regression first: ownership, read-only customers/private notes, invalid/cross-quotation input, version conflicts/retries, schedule-state gates and deleted-item history.
- [x] Add model/migration and focused `jobs/schedule_work_items.py`; additive routes only.
- [x] Frontend regression first: disclosure, separate step statuses, private notes, drafts, retry/conflict and read-only mode.
- [x] Add isolated `ScheduleWorkItems` component, scoped CSS and one insertion into WorkSchedules; account/schedule-keyed resources, no polling draft overwrite.
- [x] Verify backend workflows/permissions, migration drift and disposable migration application; frontend tests/lint/build; native Python Playwright desktop/mobile walkthrough.
- [x] Independent security review, fix concrete issues, document results and remaining limitations. Do not alter real email settings or send messages.
