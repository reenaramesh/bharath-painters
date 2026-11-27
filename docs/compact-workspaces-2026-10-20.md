# Contractor workspace refinements — 20 October 2026

The existing `frontend` application was updated. No backend contracts, database migrations, separate mobile application, deployment or user development servers were changed.

## Screens and navigation

- **Dashboard:** removed Lead pipeline. Follow-ups, overdue indicators and site visits share Today & upcoming. Compact workflow queues sit in the right column alongside Messages & requests. Collection balances remain visible once above the workspace. Pagination, retry, counts and queue destinations remain available.
- **Work schedules:** replaced the misaligned seven-column/eight-child layout with five matching summary columns: project, dates, status, assigned painters and details. Contractor authorization stays with status. Assigned names and assignment statuses remain visible. Manage painters is the sole assignment entry. Advance requests, direct payments, customer submissions, receipt confirmation/download, cancellation and work progress remain in View details with their existing permission and state checks.
- **Date changes:** removed the redundant back button, retained the shared tabs outside the short header wrapper, and added recoverable list loading errors with a retry action. Existing rows are retained if a refresh fails.
- **Completed work:** shared schedule tabs are available here too. The duplicate completed-work preview was removed from the schedules page.
- **Sidebar:** authorized schedules and completed work share Work schedules. Existing menu visibility filtering happens before consolidation; hiding either destination preserves the remaining entry.
- **Shared tabs:** hiring, schedules and contractor work network tabs retain active route highlighting, horizontal active-link/focus reveal, sticky positioning below the top header, and stacked-strip offsets. Compact colourful icons, pastel surfaces and restrained hover/focus shadows follow the supplied screenshots. Reduced-motion preferences are respected.

## Navigation to review

Dashboard → Work schedules → Manage painters or View details.

Work schedules → Change work dates → Change dates.

Work schedules → Completed work.

Jobs & Applications and the work network retain their existing destinations through their visible route tabs.

## Verification

- Frontend suite: 297 tests passed. A final focused rerun passed all 20 schedule, error recovery, permission filtering, queue pagination and tab checks after the last visual adjustments.
- Frontend contracts type check and scoped lint passed.
- Production build passed.
- Real-API browser journey passed with 19 screenshots at 360, 390, 430, 768 and 1440 pixels. Checked dashboard queues, contractor-authorized schedule alignment, the painter dialog, advance actions, change-date dialog, completed-work tabs, hiring tabs and sticky positioning during scroll. No JavaScript errors or API responses of 400 or higher occurred. Evidence is recorded in `output/compact-workspaces/`, with run details in `browser-result.json` and `output/compact-browser.log`.

The hosted dashboard could not be opened with the web tool; the user's supplied authenticated screenshots were used as the design reference. The original reschedule request failure was not reproduced against the isolated real backend; the new error retry behavior is separately covered by a rendered regression.

## Implementation files

- `frontend/src/pages/WorkSchedules.jsx`, `WorkReschedules.jsx`, `CompletedWork.jsx` and `jobs-schedules.css`: schedule summaries, retained detail actions, loading recovery and related navigation.
- `frontend/src/pages/ContractorDashboard.jsx`, `contractor-dashboard.css` and `frontend/src/components/ContractorWorkflowAttention.jsx`: consolidated agenda and compact queue placement with one shared data/pagination state.
- `frontend/src/components/Sidebar.jsx` and `frontend/src/utils/hiringNavigation.js`: permission-filtered schedule workspace grouping.
- `frontend/src/components/HiringWorkspaceNav.jsx`, `ScheduleWorkspaceNav.jsx`, `WorkNetworkTabs.jsx`, `WorkOrderNetworkTabs.jsx`, `useWorkspaceTabs.js` and `frontend/src/styles/reference-theme.css`: consistent active, sticky route tabs and appearance.
- Focused renderer/helper tests and `qa/compact_workspaces_check.py`: regression and real-API browser verification.
