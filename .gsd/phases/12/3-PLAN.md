---
phase: 12
plan: 3
wave: 2
depends_on:
  - 12.1
gap_closure: false
---

# Plan 12.3: Connected Brand CRM Hub UI (HomeRefix Control Center)

## Objective
Build a clean, Swiss Slate + Orange React workspace (`/connected-sites` and `/connected-sites/:slug`) on top of the hardened `client_hub` REST API so Bharath App acts as the operational CRM and promotion control center for **HomeRefix** (and future connected brand websites) — managing enquiries, CRM promotion, calculator pricing, listings/gallery, directory users, API keys, webhooks, and audit logs.

## Context
Load these files for context:
- `.gsd/SPEC.md`
- `backend/client_hub/urls.py`
- `backend/client_hub/serializers.py`
- `frontend/src/App.jsx`
- `frontend/src/config/navigation.js`
- `frontend/src/config/routePresentation.js`
- `frontend/src/components/WorkspaceHubTabs.jsx`
- `frontend/src/pages/AdminIntegrations.jsx`
- `frontend/src/components/ui.jsx`

## Tasks

<task type="auto">
  <name>Create clientHubApi wrapper and query-builder unit tests</name>
  <files>
    frontend/src/utils/clientHubApi.js
    frontend/src/utils/clientHubApi.test.mjs
  </files>
  <action>
    Create `frontend/src/utils/clientHubApi.js` using existing `../api/client`:
    - Pure helper functions:
      - `buildInquiryQuery({ promotion_status, source, q, page, page_size })` (omits empty values, trims strings).
      - `buildListingQuery({ listing_type, status, q, page, page_size })`.
      - `extractClientHubError(err, fallback)` (handles DRF `{ detail }`, field errors, and `409 Conflict` revision message cleanly without leaking raw stack traces).
    - API methods mapping 1:1 to `backend/client_hub/urls.py`:
      - `listWorkspaces`, `getWorkspace`, `updateWorkspace`
      - `listInquiries`, `promoteInquiry`, `markInquirySpam`
      - `getPricingCatalog`, `savePricingCatalog` (always sends current `revision`)
      - `listDirectoryUsers`
      - `listListings`, `createListing`, `updateListing`, `deleteListing`
      - `listApiKeys`, `createApiKey`, `revokeApiKey`
      - `listMembers`, `upsertMember`, `listWebhooks`, `createWebhook`, `deleteWebhook`, `listAuditLogs`
    - Add `frontend/src/utils/clientHubApi.test.mjs` using `node:test` covering empty/populated query builders, `409` error formatting, field-error flattening, and fallback behavior.

    AVOID: Caching API keys or HMAC secrets in `localStorage` or `sessionStorage`.
    USE: In-memory React state with a one-time copy dialog for newly generated secrets.
  </action>
  <verify>Set-Location frontend; node --test src/utils/clientHubApi.test.mjs</verify>
  <done>`clientHubApi.js` maps every `client_hub` endpoint cleanly and `clientHubApi.test.mjs` passes all cases (including negative/error inputs).</done>
</task>

<task type="auto">
  <name>Build ClientHub workspace page with 6 focused tabs</name>
  <files>
    frontend/src/pages/ClientHub.jsx
  </files>
  <action>
    Create `frontend/src/pages/ClientHub.jsx` styled with Swiss Slate + Orange (`#EA580C`) & Obsidian Pro tokens (`44px` min control height, `16px` mobile inputs, responsive card stack on `375px`):
    - Workspace selector header for multi-brand readiness (defaults to first authorized workspace, e.g. `homerefix`, synced with URL param `:slug`).
    - Friendly empty state if no workspaces are provisioned yet (with Admin guidance to run `bootstrap_client_workspace` or create one — kept strictly on authenticated Admin/Contractor screen).
    - 6 clean tabs:
      1. **Overview & Channels**: counts from `workspace.counts` (total enquiries, staged awaiting phone, users, listings, published listings, active keys), inquiry source breakdown computed from loaded enquiries (`calculator`, `google_ads_lp`, `direct_whatsapp`, `site_inspection`, etc.), and 1-click links into `/opportunities`, `/site-visits`, `/property-management`.
      2. **Enquiries & Leads**: search + status/source filters, desktop table / mobile cards, 1-click **Promote to Lead** (inline mobile prompt when `normalized_phone` is empty), **Mark Spam**, and direct link to `/opportunities/:lead` once promoted.
      3. **Calculator Pricing**: JSON textarea editor with clear current `revision` badge, save button sending `revision`, and explicit **Reload latest** action on `409 Conflict` so nobody overwrites concurrent edits.
      4. **Listings & Gallery**: filter by `PROPERTY_LISTING` / `GALLERY_ITEM`, create/edit modal or panel (`title`, `external_id`, `slug`, `status`, `locality`, `category`, safe `media_urls` list, `attributes` JSON, private `internal_evidence`), delete with `confirmAction`.
      5. **Users Directory**: searchable read-only list of external contact profiles showing linked CRM customer badge (never displaying passwords/tokens).
      6. **Keys, Webhooks & Audit**: Admin-only (`workspace.can_manage` + `user.role === "ADMIN"` for keys/members/webhooks) one-time key creation dialog (warning that key + HMAC secret won't be shown again), revoke button, HTTPS webhook add/delete, member role assignment, and paginated audit log (visible to authorized workspace members).

    AVOID: Reintroducing legacy blue/purple styles or exposing admin-only actions (`api-keys`, `webhooks`, `members`) to `VIEWER` or non-admin users.
    USE: Existing `PageHeader`, `SectionCard`, `StatCard`, `StatusBadge`, `Button`, `EmptyState`, `ErrorState`, `LoadingState` from `../components/ui`, and `confirmAction`.
  </action>
  <verify>npm.cmd --prefix frontend run lint; npm.cmd --prefix frontend run typecheck</verify>
  <done>`ClientHub.jsx` compiles cleanly with zero lint/type errors, handles loading/empty/error/409 states, and keeps all interactive controls >= 44px on mobile.</done>
</task>

<task type="auto">
  <name>Wire Connected Sites routes and navigation hubs</name>
  <files>
    frontend/src/App.jsx
    frontend/src/config/navigation.js
    frontend/src/config/routePresentation.js
    frontend/src/components/WorkspaceHubTabs.jsx
  </files>
  <action>
    - Add lazy route imports and `<Route>` entries inside `ProtectedRoute` + `DashboardLayout` in `frontend/src/App.jsx`:
      - `/connected-sites` -> `<ClientHub />`
      - `/connected-sites/:slug` -> `<ClientHub />`
    - Add `connected-sites` entry in `frontend/src/config/navigation.js` for `CONTRACTOR` and `ADMIN` (label: `"Connected Sites"`, route: `"/connected-sites"`). Keep `SIDEBAR_HUBS.CONTRACTOR` at **<= 9 flat hubs** by placing it inside the existing `"Customers & Visits"` hub (`WorkspaceHubTabs.jsx` `clients` tab bar — e.g. `"Connected Sites"`) instead of adding a 10th sidebar link; for `ADMIN`, list it in `"Business Setup"`.
    - Add `/^\/connected-sites(\/|$)/` mapping in `frontend/src/config/routePresentation.js` (`'crm'`, `'Connected Sites'`).
    - Run unit tests, `oxlint`, `typecheck`, and `vite build` (setting `$env:VITE_API_URL='https://api.example.com/api'` only for the build command if `.env.production` is absent, without editing any env files).

    AVOID: Adding a 10th top-level Contractor sidebar link (violates `.gsd/SPEC.md` clutter guardrail).
    USE: Existing `WorkspaceHubTabs` `clients` hub for Contractors and `Business Setup` group for Admins.
  </action>
  <verify>Set-Location frontend; node --test src/utils/clientHubApi.test.mjs; npm.cmd run lint; npm.cmd run typecheck; $env:VITE_API_URL='https://api.example.com/api'; npm.cmd run build</verify>
  <done>`/connected-sites` and `/connected-sites/:slug` build and route cleanly, Contractor sidebar remains <= 9 hubs, and lint/typecheck/tests/build all pass.</done>
</task>

## Must-Haves
After all tasks complete, verify:
- [ ] All 6 tabs of `/connected-sites/:slug` call live `client_hub` endpoints with no mock data.
- [ ] One-time API key and HMAC secret are never persisted in browser storage.
- [ ] `409 Conflict` revision mismatch on pricing catalog offers explicit reload without silent overwrite.
- [ ] Contractor sidebar stays <= 9 flat hubs.

## Success Criteria
- [ ] `clientHubApi.test.mjs`, `lint`, `typecheck`, and `vite build` all pass.
- [ ] No regressions in existing navigation or routes.
