# Contractor Jobs & Applications workspace

User request: consolidate Hiring & Network into the existing Jobs & Applications module on the contractor dashboard.

Use one contractor sidebar entry, Jobs & Applications, with existing sections reachable through the shared hiring navigation: Jobs (requirements and available painters), Applications & Invitations, Bookings & Requests, Painter Contacts and Contacts & Referrals. Retain current routes, forms, data, API calls, permissions and painter navigation. Existing direct links select the consolidated sidebar entry and the correct section. Do not merge underlying database models.

1. Add failing navigation tests for consolidation, deep-link selection, search terms, permission-filtered fallback and unchanged painter menus.
2. Consolidate only the sidebar presentation after current menu permission filtering. Reuse existing HiringWorkspaceNav, add it to available-painter and saved-contact detail screens, and align contractor headers.
3. Verify rendered section navigation/permissions, existing frontend tests, build/lint/type checking and a real contractor browser journey through all sections at phone/tablet/desktop widths.
4. Preserve business data and existing local services; document changes and stop owned test infrastructure.

Completed. Verification and navigation are recorded in `docs/contractor-hiring-workspace-2026-10-19.md`.
