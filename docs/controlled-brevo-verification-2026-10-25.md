# Controlled Brevo preparation — verification report

Date: 25 October 2026. Branch remains `main`, HEAD `2d07f5a`. The large pre-existing dirty tree is preserved; this task does not approve it for release.

**PASS:** controlled-delivery code and automated tests. **FAIL:** no remaining failing application regression in executed checks. **BLOCKED:** live send approval, hosted configuration access/deployment approval, actual API acceptance, provider delivery and Gmail receipt. No real provider requests, messages, production changes, purchase, commit, push or deployment occurred.

## What changed

- Default-off `BREVO_CONTROLLED_TEST_ENABLED`, single bare `BREVO_TEST_RECIPIENT` and separate default-off `BREVO_TEST_OTP_ENABLED`; no hardcoded recipient in runtime code.
- Extended the existing Brevo adapter: exact allowlist/purpose gate, public-email-off requirement, existing active-sender check and explicit live opt-in. No duplicate OTP/authentication service or migration.
- Private `send_controlled_brevo_test` command is dry-run by default; `--confirm-send` makes at most one send POST, with no arbitrary recipient/content option. It prints only a sanitized acceptance receipt/diagnostic. ACCEPTED is never represented as delivered.
- Controlled-aware configuration readiness in the existing public recovery guard and worker. Existing API response keys, token checks, resend rules, shared throttling and generic responses are retained.
- Forced blocking Django backend during controlled mode closes the unrelated direct support `send_mail` bypass without editing the support module. Unrelated outgoing Django mail is intentionally unavailable during testing.
- `accounts.E013` rejects unsafe controlled configuration; `accounts.W006` describes the single-recipient restriction. Explicit `AUTH_EMAIL_ENABLED=true` cannot coexist with controlled mode.
- Existing acceptance logs retain their schema; the command receipt records message ID/HTTP status privately. Provider response bodies, keys, codes and password data are never added to output.

User supplied `bharathapps26@gmail.com` for the requested sender/inbox. The operator runbook uses that exact address for both. It was not written into runtime environment configuration. Approved sender status has not been independently verified.

## Automated evidence

| Check | Result | Evidence |
|---|---|---|
| SQLite auth/permission/workflow regressions | **208 run: 204 passed, four PostgreSQL-only skips** | `output/controlled-brevo-backend-final.txt` |
| Disposable PostgreSQL 18.4 regressions/concurrency | **208/208, zero skips, exit 0; own cluster stopped** | `output/controlled-brevo-postgres-final.txt` |
| Frontend auth/consent/session/environment tests | **36/36** | `output/controlled-brevo-frontend-tests.txt` |
| Frontend full lint | **Exit 0**, 43 existing warnings | `output/controlled-brevo-lint.txt` |
| Production frontend build | **Exit 0**, 2,290 modules | `output/controlled-brevo-build.txt` |
| Local Django system check | **Exit 0**, expected local-mail `accounts.W001` | `output/controlled-brevo-system-check.txt` |
| Migration drift | **Exit 0, No changes detected** | `output/controlled-brevo-migrations-check.txt` |
| Offline production deployment guards | **18/18 expected allow/reject cases** | `output/controlled-brevo-deployment-guards-final.jsonl` |
| Source whitespace validation | `git diff --check` exit 0; existing Windows newline warnings only | Command output |
| Independent security review | No remaining blocker in focused recipient/secret/command/direct-mail review | Read-only reviewer messages |

Tests were written before implementation. Initial controlled-mode tests failed for missing gates/command/receipt, and a later regression reproduced the direct SMTP bypass before its blocking backend was added. Expected red evidence is retained in `output/controlled-brevo-red.txt` and `output/controlled-brevo-direct-mail-red.txt`. One test harness expectation was corrected from CommandError to Django's TypeError for unknown `call_command` keyword options; no permission constraint was relaxed.

The final PostgreSQL run used a newly created loopback-only cluster `backend/.qa-temp/phase5-pg-5zva5p8q`, port 50738, separate from the existing Windows PostgreSQL service and credentials. It used `--skip-migration-rehearsal` and tests current-model behavior; no new migration exists in this feature. Phase 5's separate 249-migration rehearsal remains historical schema evidence, not a new production-data rehearsal. The QA cluster was stopped; the existing `postgresql-x64-18` service was left running and untouched.

The 12 new controlled tests cover recipient/alias/list/header rejection; invalid config/provider/public toggle; staged purpose opt-in; safe command dry run and confirmed receipt; wrong/inactive sender; sanitized provider failure/timeout; existing queued recovery with allowed/disallowed accounts; mode-off command denial; deployment rejection; and direct Django mail blocking. All Brevo GET/POST calls are mocked. Existing regression tests cover OTP expiry/replay, registration/resend, reset one-time use, rate limits, all seeded roles and PostgreSQL concurrency.

## Not performed / remaining gates

There was no new manual browser/device walkthrough or actual Gmail/API-to-browser delivery journey. Phase 4/5 browser evidence remains baseline evidence, not proof of these new real-delivery steps. No actual Brevo sender/account, key, quota, API response, delivered event, Gmail inbox or spam placement was accessed. File and locmem email do not prove real delivery.

Phase 4 and 5 reports/manifests were reviewed; no Phase 6 authentication report exists in this repository. Hosted Render/Vercel settings, real shared Redis and ingress behavior remain unverified. A separately approved rollout, one harmless real send, provider log/Gmail confirmation, and then separate OTP opt-in are required. Existing production records must not be used for registration/reset testing without explicit authorization for those writes.

Transport timeout/connection/audit failures can leave acceptance unknown even when the existing log status is FAILED. Inspect Brevo logs and Gmail before retrying; no automatic retry is added to the test command. Runtime sender validation and an HTTP 201 message ID establish acceptance only.

See [exact setup and operator steps](controlled-brevo-delivery-2026-10-25.md) and [the 15-file manifest](controlled-brevo-changed-files-2026-10-25.txt).
