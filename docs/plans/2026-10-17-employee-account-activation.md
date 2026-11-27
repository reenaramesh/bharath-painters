# Employee Account Activation and Connected Workforce Flow

## Scope
Reuse `BharathUser` as the single login identity and `ContractorApplicatorTeam` as the contractor-scoped employee relationship. Preserve existing attendance, ledger, assignment, and payment rows. Do not change salary calculations or activate pending Phase 2 schema migrations.

## Implementation sequence
1. Add focused API integration tests for linking an existing verified painter account by its verified mobile, preventing duplicate users/profiles or changing existing credentials/history, rejecting unsafe account matches, and supporting the same user under multiple contractors.
2. Update contractor employee creation to reuse a matching verified `BharathUser`, reuse an existing in-house membership idempotently, preserve other membership types, and issue password activation only for accounts that have no usable password.
3. Update employee self-service APIs to select a contractor membership explicitly when the employee has multiple active employers, while keeping the existing single-employer response shape compatible. Verify attendance submission, contractor approval, and employee earnings remain scoped to the selected membership.
4. Update the connected React and Expo employee workspaces to select the employer where needed and display that employer's assignments, attendance, earnings, bonuses, and recorded transactions without changing the freelance hiring/booking workflows.
5. Run focused Django integration tests, relevant frontend tests/build, Expo typecheck/tests, and schema drift checks. Do not apply migrations, push, or deploy.

## Security and preservation checks
- Contractor endpoints stay restricted to verified contractors and only their own memberships.
- Existing Painter accounts must be active, verified Painter accounts with an exactly matching normalized mobile; arbitrary account IDs cannot be linked through the create-employee endpoint.
- A painter cannot select another user's membership for self-service or attendance.
- Contractor approval remains the only path from employee-submitted attendance to earning postings.
- Use existing relations and constraints; no duplicate employee, painter, or login model.
