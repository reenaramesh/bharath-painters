# Frontend route inventory

Status: **inventoried**, not transformed. Captured 28 October 2026 from App.jsx and navigation metadata. Frontend-only audit; no authorization, data, route or backend changes.

104 route patterns: 89 authenticated, 10 public, 4 development-only and 1 fallback. 88 distinct routed page components; 98 page JSX files including unrouted reusable/legacy pages.

Navigation intent is not authorization. Many protected routes have only authentication at the route layer and rely on page guards plus backend permissions. The JSON preserves these separately and includes page role evidence.

## Account roles and guards

- Actual account roles: CONTRACTOR, PAINTER, CUSTOMER, ADMIN, SUPPORT.
- Employees use PAINTER accounts with active in-house memberships. Preserve loading/unavailable eligibility; do not expose freelance actions on errors.
- VerifiedContractorRoute checks the CONTRACTOR role, not verification status.
- ProviderProfileRoute allows CONTRACTOR and PAINTER; old profile URLs redirect to merged settings tabs.
- Dashboard dispatches ADMIN to AdminDashboard, SUPPORT to SupportWorkspace, PAINTER to applicator dashboard, CONTRACTOR to ContractorDashboard. Customers use /customer-dashboard.

## Transformation batches

### development-previews

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /preview/settings | MergedSettingsPreview | No exact navigation intent | development-only |
| /preview/subcontract-work-orders | SubcontractWorkOrdersPreview | No exact navigation intent | development-only |
| /preview/sidebar | SidebarPreview | No exact navigation intent | development-only |
| /preview/bharath-apps | BharathAppsPreview | No exact navigation intent | development-only |

### public-auth-and-entry

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /contractor-profile/:bharathId | PublicContractorProfile | No exact navigation intent | public |
| /login | Login | No exact navigation intent | public |
| /share-contact | ShareContact | No exact navigation intent | public |
| /register | Register | No exact navigation intent | public |
| /customer-register | CustomerRegister | No exact navigation intent | public |
| /customer-link/:token | CustomerShareLink | No exact navigation intent | public |
| /employee-activation/:token | InHouseEmployeeActivation | No exact navigation intent | public |
| /join/property/:token | JoinProperty | No exact navigation intent | public |
| /forgot-password | ForgotPassword | No exact navigation intent | public |
| /verify-email | VerifyEmail | No exact navigation intent | public |
| * | /dashboard ? /dashboard | No exact navigation intent | fallback |

### shared-dashboards-communication

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /dashboard | Dashboard | CONTRACTOR, PAINTER, ADMIN | ProtectedRoute |
| /applicator | Dashboard | CONTRACTOR, PAINTER, ADMIN | ProtectedRoute |
| /completed-projects | ContractorCompletedProjects | CONTRACTOR | VerifiedContractorRoute |
| /painter-contacts | PainterContacts | CONTRACTOR | ProtectedRoute |
| /messages | Chat | CONTRACTOR, PAINTER, CUSTOMER | ProtectedRoute |
| /colors-shades | ColorsShades | CONTRACTOR, PAINTER, CUSTOMER | ProtectedRoute |
| /service-requests | ServiceRequests | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /painter-seeking | PainterSeeking | CONTRACTOR, PAINTER | ProtectedRoute |
| /find-painter | /applicator-bookings ? /applicator-bookings | CONTRACTOR | ProtectedRoute |
| /painter-assignments | PainterAssignments | PAINTER | ProtectedRoute |
| /contractor-revenue | ContractorRevenue | CONTRACTOR | VerifiedContractorRoute |
| /activity-log | ActivityLog | CONTRACTOR, PAINTER, CUSTOMER, ADMIN | ProtectedRoute |
| /measurement-trial | MeasurementTrial | CONTRACTOR | ProtectedRoute |
| /reports | Reports | CONTRACTOR, ADMIN | ProtectedRoute |

### customer-portal

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /customer-dashboard | CustomerDashboard | CUSTOMER | ProtectedRoute |
| /customer/connections | CustomerConnections | CUSTOMER | ProtectedRoute |
| /customer/profile | CustomerProfile | CUSTOMER | ProtectedRoute |
| /customer/connection-requests | /customer/connections ? /customer/connections | CUSTOMER | ProtectedRoute |
| /customer-reviews | CustomerContractorReviews | CUSTOMER | ProtectedRoute |
| /measurement-access | MeasurementAccess | CUSTOMER | ProtectedRoute |
| /customer-quotations | CustomerQuotations | CUSTOMER | ProtectedRoute |
| /customer-quotations/:id | CustomerQuotation | CUSTOMER | ProtectedRoute |
| /customer-invoices | CustomerInvoices | CUSTOMER | ProtectedRoute |
| /customer-properties | CustomerProperties | CUSTOMER | ProtectedRoute |
| /customer-properties/:id | CustomerPropertyDetail | CUSTOMER | ProtectedRoute |
| /customer-properties/:id/access | PropertyAccess | CUSTOMER | ProtectedRoute |

### account-settings

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /profile | ProfileCard | CONTRACTOR, PAINTER, ADMIN, SUPPORT | ProtectedRoute |
| /account-security | RecoveryEmailSettings | CONTRACTOR, PAINTER, ADMIN, CUSTOMER, SUPPORT | ProtectedRoute |
| /appearance | AppearanceSettings | CUSTOMER, ADMIN, SUPPORT | ProtectedRoute |
| /my-packages | ContractorPackages | CONTRACTOR, PAINTER | ProtectedRoute |
| /settings | Settings | CONTRACTOR, PAINTER | ProviderProfileRoute |
| /provider-profile | /settings?tab=trade ? /settings?tab=trade | CONTRACTOR, PAINTER | ProviderProfileRoute |
| /contractor-theme | /settings?tab=appearance ? /settings?tab=appearance | CONTRACTOR, PAINTER | VerifiedContractorRoute |

### admin-support-analytics

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /contractors | Contractors | ADMIN | ProtectedRoute |
| /painters | Painters | ADMIN | ProtectedRoute |
| /support-tickets | SupportTickets | CONTRACTOR, PAINTER, ADMIN, CUSTOMER, SUPPORT | ProtectedRoute |
| /support-workspace | SupportWorkspace | SUPPORT | ProtectedRoute |
| /support-staff | SupportStaff | ADMIN | ProtectedRoute |
| /admin-integrations | AdminIntegrations | ADMIN | ProtectedRoute |
| /application-analytics | ApplicationAnalytics | ADMIN | ProtectedRoute |
| /application-analytics/modules/:moduleId | ApplicationAnalytics | ADMIN | ProtectedRoute |
| /billing | AdminBilling | ADMIN | ProtectedRoute |
| /packages | Billing | ADMIN | ProtectedRoute |
| /revenue | AdminRevenue | ADMIN | ProtectedRoute |
| /customer-connections | AdminCustomerConnections | ADMIN | ProtectedRoute |

### workforce-and-work-management

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /painters/contacts/:id | PainterContactDetail | CONTRACTOR | ProtectedRoute |
| /painters/contacts | /painter-contacts ? /painter-contacts | CONTRACTOR | ProtectedRoute |
| /work-schedules | WorkSchedules | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /work-schedules/:scheduleId | WorkSchedules | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /work-changes | WorkChanges | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /work-reschedules | WorkReschedules | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /completed-work | CompletedWork | CONTRACTOR, CUSTOMER | ProtectedRoute |
| /jobs | Jobs | CONTRACTOR, PAINTER | ProtectedRoute |
| /job-activity | JobActivity | PAINTER, CONTRACTOR | ProtectedRoute |
| /applicator-team | ApplicatorTeam | CONTRACTOR | ProtectedRoute |
| /in-house-applicators | InHouseApplicators | CONTRACTOR, PAINTER | ProtectedRoute |
| /in-house-applicators/new | InHouseEmployeeCreate | CONTRACTOR, PAINTER | ProtectedRoute |
| /in-house-applicators/:id | InHouseEmployeeDetail | CONTRACTOR, PAINTER | ProtectedRoute |
| /in-house-earnings | InHouseEarnings | PAINTER | ProtectedRoute |
| /work-reviews | WorkReviews | CONTRACTOR, PAINTER | ProtectedRoute |
| /applicator-availability | ApplicatorAvailability | PAINTER | ProtectedRoute |
| /applicator-bookings | ApplicatorBookings | PAINTER, CONTRACTOR | ProtectedRoute |
| /contractor-network | ContractorNetwork | CONTRACTOR | VerifiedContractorRoute |
| /subcontract-work-orders | SubcontractWorkOrders | CONTRACTOR | VerifiedContractorRoute |
| /subcontract-work-orders/:id | SubcontractWorkOrderDetail | CONTRACTOR | VerifiedContractorRoute |
| /applicator-profile | LegacyPersonalSettingsRedirect ? /settings?tab=personal (PAINTER) or company (CONTRACTOR) | CONTRACTOR, PAINTER | LegacyPersonalSettingsRedirect |
| /work-photos | WorkPhotos | CONTRACTOR, PAINTER, CUSTOMER, ADMIN | ProtectedRoute |

### crm-and-property

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /customers | Customers | CONTRACTOR | ProtectedRoute |
| /call-inbox | CallInbox | CONTRACTOR | ProtectedRoute |
| /customers/:id | CustomerDetail | CONTRACTOR | ProtectedRoute |
| /tasks | Tasks | CONTRACTOR | ProtectedRoute |
| /leads | Leads | No exact navigation intent | ProtectedRoute |
| /opportunities | Opportunities | CONTRACTOR, PAINTER | ProtectedRoute |
| /opportunities/new | NewOpportunity | CONTRACTOR, PAINTER | ProtectedRoute |
| /opportunities/:id | OpportunityDetail | CONTRACTOR, PAINTER | ProtectedRoute |
| /site-visits | SiteVisits | CONTRACTOR | ProtectedRoute |
| /properties | Properties | CONTRACTOR | ProtectedRoute |
| /properties/:id | PropertyDetail | CONTRACTOR | ProtectedRoute |

### quotation-measurement-finance

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /customers/:id/project-account | CustomerProjectAccount | CONTRACTOR | VerifiedContractorRoute |
| /customers/:id/quotations | CustomerQuotationHistory | CONTRACTOR | ProtectedRoute |
| /invoices | Invoices | CONTRACTOR | VerifiedContractorRoute |
| /properties/:id/measurements | MeasurementCalculator | CONTRACTOR | ProtectedRoute |
| /quotations | Quotations | CONTRACTOR | VerifiedContractorRoute |
| /quotations/new | QuotationBuilder | CONTRACTOR | VerifiedContractorRoute |
| /quotations/new-measured | QuotationBuilder | CONTRACTOR | VerifiedContractorRoute |
| /quotations/:id | QuotationDetail | CONTRACTOR | VerifiedContractorRoute |
| /quotations/new-manual | QuotationBuilder | CONTRACTOR | VerifiedContractorRoute |
| /quotations/:id/edit | QuotationEdit | CONTRACTOR | VerifiedContractorRoute |

### catalogue-and-business-settings

| Route | Page / redirect | Nav roles | Wrapper |
|---|---|---|---|
| /master-services | MasterServices | CONTRACTOR, ADMIN | ProtectedRoute |

## Critical flows to preserve

- Public login/password recovery/email verification, customer share/join tokens, employee activation and public contractor profiles. Do not log tokens, credentials or form content.
- CRM leads/follow-ups and assignment permission differences; customer/contact/property linkage and unsaved drafts.
- Property measurements ? quotation creation/edit/version/submit ? PDF/share ? work schedule/start/checklist/completion/rework ? invoice/payment/receipt. Preserve existing numbers, calculated money, snapshots, route IDs and tab/query parameters.
- Jobs/applications/bookings/assignments, PAINTER freelance vs in-house eligibility, employer-specific attendance and earnings.
- Customer property sharing/access, approved quotations/invoices and progress visibility.
- Admin billing/revenue/staff/integrations/analytics and SUPPORT recovery actions remain distinct; admin activity reports stay admin-only.
- Global search, notifications/read actions, language, QR, sidebar rail/drawer, focus/Escape/inert, mobile bottom navigation, account/theme preferences, logout, confirmation and unsaved-draft guards.

## Shared UI and style risks

- main.jsx imports index/font/App/reference-theme/role-dashboards/pilot CSS, while pages import their own CSS lazily. Base tokens, Tailwind utilities, shared application-ui and high-specificity legacy overrides overlap. Explicit role/surface scoping is safer than broad .bp-ui changes.
- DashboardLayout gives contractor-shell to all themed roles; it is not a Contractor-only guard. Existing bp-saas-pilot is Contractor-only; full rollout must explicitly name all actual roles.
- Shared ui components (PageHeader, Button, SectionCard, StatCard, StatusBadge, Dialog, loading/error/empty states) coexist with inline rounded/border cards and bespoke page classes. Standardize visual adapters before replacing handlers.
- Repeated list/table ? mobile card transformations exist globally and per module. Preserve row headers, labels and data-mobile-table=keep opt-outs.
- Several pages embed modal/form details inline while others use shared Dialog/ConfirmationProvider. Preserve focus restoration, confirmation and scroll behavior.
- Reusable or legacy page JSX not directly routed is listed in JSON; do not remove it just because it is not a route leaf.

## Verification matrix

For every batch: build/lint/contracts, its focused node tests, desktop 1440 and mobile 360/390/430, role and employee-context checks, loading/error/empty/long-content states, keyboard/focus/reduced motion, real supported links and API invariance. Public/token pages also need unauthenticated checks; reports require ordinary-role denial. Dev previews are not production authorization paths.

## Explicit alias handling

/applicator renders Dashboard; quotation new/new-measured/new-manual render the same QuotationBuilder. Work schedule list/detail and analytics overview/module detail reuse their own page components. Redirect aliases are recorded individually in JSON: customer connection requests, old painter contacts, find-painter, provider-profile, applicator-profile and contractor-theme. The wildcard redirects to /dashboard; there is no explicit root-route page.

module_key reuses the existing canonical analytics taxonomy when possible (parameter names normalized); fallback values are inventory labels, not new routes or permission rules. Public entry pages retain distinct route records even when sharing a batch.
