# Contractor Jobs & Applications workspace — 19 October 2026

Navigation: **Hiring & Network → Jobs & Applications**.

The contractor sidebar now has one hiring entry. Its existing workspace sections are:

1. Jobs — work requirements and available painters.
2. Applications & Invitations.
3. Bookings & Requests.
4. Painter Contacts, including saved-contact details.
5. Contacts & Referrals.

The existing routes and page actions remain available. All enabled hiring routes/deep links highlight the same sidebar entry, while the selected section is highlighted inside the workspace. On narrow screens the section strip scrolls to reveal the selected section. Searching the sidebar by an enabled section's name finds Jobs & Applications. Booking notifications appear on the consolidated entry.

Consolidation happens after existing menu-visibility filtering. Disabled sections stay absent from the workspace and search metadata. When Jobs is disabled, the combined entry opens the first enabled section. Hiding every hiring section removes the combined entry. Existing role/employment navigation and the painter section ordering are retained.

No backend APIs, database models, hiring records or permission rules were changed. The work uses the existing `frontend` web application.

Verification: 280 frontend tests passed, including consolidation, deep links, permission fallback, unrelated navigation and rendered workspace sections. Type checking, lint and production build passed; existing lint warnings remain. The real-browser check passed in 115.648 seconds using disposable Django/PostgreSQL data: one sidebar entry, existing job-posting dialog, all sections, loaded saved-contact details, available painters, sidebar persistence and responsive active-section visibility. Forty captures cover widths 360, 390, 430, 768 and 1440; representative phone/desktop images were visually reviewed. All 74 API requests completed without unexpected failures, with zero JavaScript errors. Screenshots and logs are under ignored `output/hiring-workspace/`.

No commit, push or deployment was performed.
