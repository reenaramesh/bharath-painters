# Premium transformation route checklist

Original inventory preserved in route-audit.json. Shared presentation applies to production public/authenticated surfaces. A rendered fixture is not an end-to-end workflow test. Redirects and missing API fixtures are listed explicitly; four development routes are excluded.

| Route | Page | Presentation | Browser status | Fixture limits |
| --- | --- | --- | --- | --- |
| /preview/settings |  | development-only | excluded |  |
| /preview/subcontract-work-orders |  | development-only | excluded |  |
| /preview/sidebar |  | development-only | excluded |  |
| /preview/bharath-apps |  | development-only | excluded |  |
| /contractor-profile/:bharathId | frontend/src/pages/PublicContractorProfile.jsx | shared system applied | fixture_limited | /accounts/verify-page/BP-QA-UI/ |
| /login | frontend/src/pages/Login.jsx | shared system applied | rendered |  |
| /share-contact | frontend/src/pages/ShareContact.jsx | shared system applied | rendered |  |
| /register | frontend/src/pages/Register.jsx | shared system applied | rendered |  |
| /customer-register | frontend/src/pages/CustomerRegister.jsx | shared system applied | rendered |  |
| /customer-link/:token | frontend/src/pages/CustomerShareLink.jsx | shared system applied | fixture_limited | /quotations/customer-link/QA-INVALID-TOKEN/ |
| /employee-activation/:token | frontend/src/pages/InHouseEmployeeActivation.jsx | shared system applied | fixture_limited | /jobs/my-team/employee-activation/QA-INVALID-TOKEN/ |
| /join/property/:token | frontend/src/pages/JoinProperty.jsx | shared system applied | fixture_limited | /quotations/property-invitations/token/QA-INVALID-TOKEN/ |
| /forgot-password | frontend/src/pages/ForgotPassword.jsx | shared system applied | rendered |  |
| /verify-email | frontend/src/pages/VerifyEmail.jsx | shared system applied | rendered |  |
| /dashboard | frontend/src/pages/Dashboard.jsx | shared system applied | rendered |  |
| /applicator | frontend/src/pages/Dashboard.jsx | shared system applied | rendered |  |
| /customer-dashboard | frontend/src/pages/CustomerDashboard.jsx | shared system applied | rendered |  |
| /customer/connections | frontend/src/pages/CustomerConnections.jsx | shared system applied | rendered |  |
| /customer/profile | frontend/src/pages/CustomerProfile.jsx | shared system applied | rendered |  |
| /customer/connection-requests |  | shared system applied | redirected |  |
| /profile | frontend/src/pages/ProfileCard.jsx | shared system applied | fixture_limited | /accounts/profile-card/ |
| /customer-reviews | frontend/src/pages/CustomerContractorReviews.jsx | shared system applied | rendered |  |
| /completed-projects | frontend/src/pages/ContractorCompletedProjects.jsx | shared system applied | fixture_limited | /accounts/profile-card/projects/ |
| /account-security | frontend/src/pages/RecoveryEmailSettings.jsx | shared system applied | rendered |  |
| /appearance | frontend/src/pages/AppearanceSettings.jsx | shared system applied | rendered |  |
| /contractors | frontend/src/pages/Contractors.jsx | shared system applied | fixture_limited | /accounts/contractors/ |
| /painters | frontend/src/pages/Painters.jsx | shared system applied | fixture_limited | /accounts/painters/ |
| /painter-contacts | frontend/src/pages/PainterContacts.jsx | shared system applied | fixture_limited | /accounts/painter-contacts/ |
| /painters/contacts/:id | frontend/src/pages/PainterContactDetail.jsx | shared system applied | fixture_limited | /accounts/painter-contacts/711/ |
| /painters/contacts |  | shared system applied | fixture_limited | /accounts/painter-contacts/ |
| /customers | frontend/src/pages/Customers.jsx | shared system applied | rendered |  |
| /call-inbox | frontend/src/pages/CallInbox.jsx | shared system applied | fixture_limited | /call-inbox/events/ |
| /customers/:id | frontend/src/pages/CustomerDetail.jsx | shared system applied | fixture_limited | /call-inbox/customers/711/events/ |
| /customers/:id/project-account | frontend/src/pages/CustomerProjectAccount.jsx | shared system applied | fixture_limited | /billing/customers/711/project-finance/ |
| /customers/:id/quotations | frontend/src/pages/CustomerQuotationHistory.jsx | shared system applied | rendered |  |
| /invoices | frontend/src/pages/Invoices.jsx | shared system applied | rendered |  |
| /tasks | frontend/src/pages/Tasks.jsx | shared system applied | rendered |  |
| /messages | frontend/src/pages/Chat.jsx | shared system applied | fixture_limited | /quotations/contractor-connections/ |
| /colors-shades | frontend/src/pages/ColorsShades.jsx | shared system applied | fixture_limited | /quotations/colour-comparison/draft/ |
| /service-requests | frontend/src/pages/ServiceRequests.jsx | shared system applied | rendered |  |
| /support-tickets | frontend/src/pages/SupportTickets.jsx | shared system applied | rendered |  |
| /support-workspace | frontend/src/pages/SupportWorkspace.jsx | shared system applied | rendered |  |
| /support-staff | frontend/src/pages/SupportStaff.jsx | shared system applied | fixture_limited | /quotations/support-workspace/audit/ |
| /admin-integrations | frontend/src/pages/AdminIntegrations.jsx | shared system applied | rendered |  |
| /application-analytics | frontend/src/pages/ApplicationAnalytics.jsx | shared system applied | rendered |  |
| /application-analytics/modules/:moduleId | frontend/src/pages/ApplicationAnalytics.jsx | shared system applied | rendered |  |
| /measurement-access | frontend/src/pages/MeasurementAccess.jsx | shared system applied | rendered |  |
| /customer-quotations | frontend/src/pages/CustomerQuotations.jsx | shared system applied | rendered |  |
| /customer-quotations/:id | frontend/src/pages/CustomerQuotation.jsx | shared system applied | rendered |  |
| /customer-invoices | frontend/src/pages/CustomerInvoices.jsx | shared system applied | fixture_limited | /quotations/customer-portal/invoices/ |
| /customer-properties | frontend/src/pages/CustomerProperties.jsx | shared system applied | rendered |  |
| /customer-properties/:id | frontend/src/pages/CustomerPropertyDetail.jsx | shared system applied | rendered |  |
| /customer-properties/:id/access | frontend/src/pages/PropertyAccess.jsx | shared system applied | rendered |  |
| /work-schedules | frontend/src/pages/WorkSchedules.jsx | shared system applied | rendered |  |
| /work-schedules/:scheduleId | frontend/src/pages/WorkSchedules.jsx | shared system applied | rendered |  |
| /work-changes | frontend/src/pages/WorkChanges.jsx | shared system applied | rendered |  |
| /work-reschedules | frontend/src/pages/WorkReschedules.jsx | shared system applied | rendered |  |
| /completed-work | frontend/src/pages/CompletedWork.jsx | shared system applied | rendered |  |
| /leads | frontend/src/pages/Leads.jsx | shared system applied | rendered |  |
| /opportunities | frontend/src/pages/Opportunities.jsx | shared system applied | rendered |  |
| /opportunities/new | frontend/src/pages/NewOpportunity.jsx | shared system applied | rendered |  |
| /opportunities/:id | frontend/src/pages/OpportunityDetail.jsx | shared system applied | rendered |  |
| /site-visits | frontend/src/pages/SiteVisits.jsx | shared system applied | rendered |  |
| /painter-seeking | frontend/src/pages/PainterSeeking.jsx | shared system applied | fixture_limited | /jobs/seeking/ |
| /find-painter |  | shared system applied | redirected |  |
| /painter-assignments | frontend/src/pages/PainterAssignments.jsx | shared system applied | rendered |  |
| /jobs | frontend/src/pages/Jobs.jsx | shared system applied | fixture_limited | /jobs/seeking/ |
| /job-activity | frontend/src/pages/JobActivity.jsx | shared system applied | rendered |  |
| /applicator-team | frontend/src/pages/ApplicatorTeam.jsx | shared system applied | rendered |  |
| /in-house-applicators | frontend/src/pages/InHouseApplicators.jsx | shared system applied | rendered |  |
| /in-house-applicators/new | frontend/src/pages/InHouseEmployeeCreate.jsx | shared system applied | rendered |  |
| /in-house-applicators/:id | frontend/src/pages/InHouseEmployeeDetail.jsx | shared system applied | fixture_limited | /jobs/in-house-applicators/711/overtime-settings/ |
| /in-house-earnings | frontend/src/pages/InHouseEarnings.jsx | shared system applied | rendered |  |
| /work-reviews | frontend/src/pages/WorkReviews.jsx | shared system applied | rendered |  |
| /billing | frontend/src/pages/AdminBilling.jsx | shared system applied | rendered |  |
| /packages | frontend/src/pages/Billing.jsx | shared system applied | rendered |  |
| /revenue | frontend/src/pages/AdminRevenue.jsx | shared system applied | rendered |  |
| /customer-connections | frontend/src/pages/AdminCustomerConnections.jsx | shared system applied | rendered |  |
| /contractor-revenue | frontend/src/pages/ContractorRevenue.jsx | shared system applied | rendered |  |
| /my-packages | frontend/src/pages/ContractorPackages.jsx | shared system applied | fixture_limited | /billing/contractor-packages/ |
| /activity-log | frontend/src/pages/ActivityLog.jsx | shared system applied | rendered |  |
| /measurement-trial | frontend/src/pages/MeasurementTrial.jsx | shared system applied | rendered |  |
| /applicator-availability | frontend/src/pages/ApplicatorAvailability.jsx | shared system applied | rendered |  |
| /applicator-bookings | frontend/src/pages/ApplicatorBookings.jsx | shared system applied | rendered |  |
| /properties | frontend/src/pages/Properties.jsx | shared system applied | rendered |  |
| /properties/:id | frontend/src/pages/PropertyDetail.jsx | shared system applied | rendered |  |
| /properties/:id/measurements | frontend/src/pages/MeasurementCalculator.jsx | shared system applied | rendered |  |
| /master-services | frontend/src/pages/MasterServices.jsx | shared system applied | fixture_limited | /quotations/master-data/apartments/ |
| /contractor-network | frontend/src/pages/ContractorNetwork.jsx | shared system applied | fixture_limited | /accounts/contractors/, /quotations/contractor-connections/ |
| /subcontract-work-orders | frontend/src/pages/SubcontractWorkOrders.jsx | shared system applied | rendered |  |
| /subcontract-work-orders/:id | frontend/src/pages/SubcontractWorkOrderDetail.jsx | shared system applied | fixture_limited | /outsourcing/work-orders/711/ |
| /settings | frontend/src/pages/Settings.jsx | shared system applied | rendered |  |
| /provider-profile |  | shared system applied | redirected |  |
| /applicator-profile |  | shared system applied | redirected |  |
| /contractor-theme |  | shared system applied | redirected |  |
| /quotations | frontend/src/pages/Quotations.jsx | shared system applied | rendered |  |
| /quotations/new | frontend/src/pages/QuotationBuilder.jsx | shared system applied | rendered |  |
| /quotations/new-measured | frontend/src/pages/QuotationBuilder.jsx | shared system applied | rendered |  |
| /quotations/:id | frontend/src/pages/QuotationDetail.jsx | shared system applied | rendered |  |
| /quotations/new-manual | frontend/src/pages/QuotationBuilder.jsx | shared system applied | rendered |  |
| /quotations/:id/edit | frontend/src/pages/QuotationEdit.jsx | shared system applied | rendered |  |
| /work-photos | frontend/src/pages/WorkPhotos.jsx | shared system applied | rendered |  |
| /reports | frontend/src/pages/Reports.jsx | shared system applied | rendered |  |
| * |  | shared system applied | redirected |  |
