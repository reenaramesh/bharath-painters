# Batch A — Public account presentation

The approved direction uses Plus Jakarta Sans, a light canvas, white 20px panels,
12px controls and blue primary actions. The existing painting illustration is the
login's main visual. No marketing claims, badges, statistics or new links were added.

## Source audit

Login already supplied `.auth-brand-panel`, `.auth-form-card` and service art.
Register supplied `.auth-registration-card` and native role buttons with
`aria-pressed`. Customer registration and password recovery used generic white
cards, while verification and employee activation already had registration cards.
Property invitations and shared-contact review had separate page classes. Customer
share links and public contractor profiles had no page-specific styling hook.
Legacy auth presentation mixed dark page backgrounds, amber icons, slate actions,
different panel radii and a separate contact palette.

The existing forms already contained real labels, autocomplete, error regions,
pending state controls and recovery branches. Those were preserved.

## Changes

- Added `frontend/src/styles/premium-auth.css`, scoped entirely under
  `body.bp-premium-ui .bp-premium-public`.
- Added presentation classes only to `Login.jsx`, `Register.jsx`,
  `CustomerRegister.jsx`, `ForgotPassword.jsx`, `VerifyEmail.jsx`,
  `InHouseEmployeeActivation.jsx`, `JoinProperty.jsx`, `CustomerShareLink.jsx`,
  `PublicContractorProfile.jsx` and `ShareContact.jsx`.
- Unified form surfaces, text contrast, native control boundaries, 44px button
  targets, visible keyboard focus, role selection, notices and mobile spacing.
  Reduced motion disables the stylesheet's transitions. The public profile keeps
  its existing adapter; this batch styles its outer page and unavailable state.

Global stylesheet import, body class and public-route wrapper are owned by the
main rollout. No auth handlers, API calls, routes, permissions, tokens or email
delivery code changed in this batch.

## Verification

- `node --test src/pages/auth-flows.test.mjs`: **24 passed** after class edits.
  Existing tests cover OTP/resend, registration, recovery errors and pending
  requests, activation expiry, password sign-in and Google callback races.
- Native Python Playwright captured all ten public routes at 1440px and 390px
  using the opt-in body/wrapper and stylesheet injected into the running dev app.
  All twenty checks had no horizontal document overflow; all rendered buttons
  met the 44px height check. Initial forms and unavailable/invitation failure
  states were inspected; these previews did not submit forms or send email.
- Viewed desktop login and mobile login, registration, recovery and unavailable
  property invitation screenshots. Existing form labels/errors remained visible.
  Preview artifacts are local under `frontend/.qa-temp/premium-auth/`.

These visual previews are presentation checks, not evidence of live account or
email delivery. Central rollout validation should also run after the main-owned
global stylesheet and public wrapper are connected.
