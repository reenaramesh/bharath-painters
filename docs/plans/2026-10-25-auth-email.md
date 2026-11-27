# Authentication email completion

User-authorized scope: registration email verification/resend and password recovery,
local file emails, optional Brevo HTTPS/sandbox, backend/frontend tests. No deployment.

## Existing implementation

- `BharathUser.recovery_email*` stores verified email separately from contact email.
- `PasswordResetOTP` already stores purpose, salted code hash, expiry, attempts and use.
- Registration request/verify uses mobile and password; recovery uses OTP then a
  timestamp-signed reset token. Existing routes and role-based login remain.
- Legacy admin email setup supports Django, Resend and SendGrid.

## Execution

1. Add failing transport and workflow tests. Resolve environment provider selection
   while keeping AUTO compatible with the existing admin setup. DEBUG defaults to
   private file emails; tests use locmem. Brevo credentials remain backend-only.
2. Guard public production registration before account creation when configured
   with a development backend or sandbox. Label sandbox audit records explicitly.
3. Reuse the current OTP model for optional customer registration emails as well as
   contractor/painter registration. Add cooldown metadata and bounded public rates.
4. Make recovery lookup/request responses generic for unknown, inactive, unverified
   and eligible accounts. Sign public challenge envelopes containing only submitted
   identity, time and randomness; retain integer challenge compatibility. Validate
   each step, bind reset tokens to current password state and consume reset once.
5. Complete React verification/resend/recovery controls, accessible states and
   cooldowns; never display development OTPs in anonymous pages.
6. Run isolated workflow/provider tests, frontend component tests/build, review the
   security paths and document exact changes and live delivery requirements.

## Preservation

No user backfill, account merging, deletion, role changes or global login gating.
Existing JWT authentication and registration identity badges remain intact. Email
verification verifies the recovery email; it does not change business approval.
Unrelated working-tree changes stay untouched. No real API email during testing.
