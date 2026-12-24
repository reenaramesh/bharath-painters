---
phase: 12
plan: 1
wave: 1
gap_closure: false
---

# Plan 12.1: HomeRefix Workspace Provisioning & Safe Data Import Pipeline

## Objective
Provide an idempotent management command to provision the `homerefix` `ClientWorkspace` (and optionally issue a one-time scoped API key + HMAC secret), harden `import_client_data` with a preflight `--validate-only` check and clean field-mapping summary report, and publish a clear import/integration runbook so live HomeRefix website data can be safely imported into Bharath App CRM with zero credential leaks or duplicates.

## Context
Load these files for context:
- `.gsd/SPEC.md`
- `backend/client_hub/models.py`
- `backend/client_hub/crypto.py`
- `backend/client_hub/lead_service.py`
- `backend/client_hub/management/commands/import_client_data.py`
- `backend/client_hub/tests.py`

## Tasks

<task type="auto">
  <name>Add idempotent bootstrap_client_workspace management command with tests</name>
  <files>
    backend/client_hub/management/commands/bootstrap_client_workspace.py
    backend/client_hub/tests.py
  </files>
  <action>
    Create `backend/client_hub/management/commands/bootstrap_client_workspace.py`:
    - Options: `--slug` (required, e.g. `homerefix`), `--name` (required, e.g. `HomeRefix`), `--owner-mobile` (required, resolves active `BharathUser` with role `CONTRACTOR` or `ADMIN`), `--domain` (optional), `--email` (optional), `--whatsapp` (optional), `--city` (default `Bangalore`), `--issue-key` (optional flag + `--key-name` default `"Primary website server"`), `--expires-in-days` (optional int `1..3650`), `--dry-run`.
    - Create or update `ClientWorkspace` idempotently inside `transaction.atomic()`. Validate owner exists and is active; raise `CommandError` otherwise.
    - Only when `--issue-key` is passed AND not `--dry-run`, create a `ClientApiKey` with `VALID_SCOPES` and encrypted HMAC secret, print `api_key` and `hmac_secret` **once** to stdout with a plain warning not to commit them, and log `WORKSPACE_BOOTSTRAPPED` / `API_KEY_CREATED` in `ClientAuditLog` **without** storing any raw key or HMAC secret in `summary` or `metadata`.
    - When `--dry-run` is passed, roll back and never emit or store raw secrets.
    - Add unit tests in `backend/client_hub/tests.py` covering:
      - `--dry-run` creates 0 workspaces and 0 keys.
      - Repeated runs with `--slug homerefix` do not duplicate `ClientWorkspace`.
      - `--issue-key` prints `bhc_` key once and audit log `metadata` / `summary` contain zero raw secret substrings.
      - Unknown `--owner-mobile` or non-contractor/non-admin owner raises `CommandError` (negative case).

    AVOID: Storing raw API keys or HMAC secrets in `ClientAuditLog`, files, or exception messages.
    USE: `generate_api_key()`, `generate_hmac_secret()`, and `encrypt_secret()` from `client_hub.crypto`.
  </action>
  <verify>backend\venv\Scripts\python.exe backend\manage.py test client_hub --verbosity=2</verify>
  <done>`bootstrap_client_workspace` runs idempotently, supports `--dry-run`, rejects invalid owners, emits one-time credentials only when requested, and all `client_hub` tests pass.</done>
</task>

<task type="auto">
  <name>Add preflight validation mode and HomeRefix-shaped import tests</name>
  <files>
    backend/client_hub/management/commands/import_client_data.py
    backend/client_hub/tests.py
  </files>
  <action>
    Extend `backend/client_hub/management/commands/import_client_data.py`:
    - Add `--validate-only` flag (alias behavior with rollback + detailed preflight JSON report on stdout):
      - `enquiries`: count rows missing `id`/`idempotency_key`, count email-only rows (will stage), count rows with phone (will promote), count duplicate `idempotency_key` inside the input file, count honeypot/spam rows.
      - `users`: run `find_forbidden_secret_keys` on every row and report offending rows + keys before writing anything (fail preflight with non-zero `CommandError` when any forbidden credential field exists in `--validate-only` or live apply unless skipped).
      - `tolet` / `gallery`: validate `external_id`/`id`, count `media_urls` dropped because non-string or unsafe scheme (`javascript:` / `data:` / `vbscript:`), count missing `memberId` references for `tolet`.
      - `pricing`: verify object structure and valid integer `revision >= 1`.
    - Add `--report-file` (optional path outside git or caller-supplied tmp path) to emit summary stats (counts & error reasons only — never PII phones/emails or secret values).
    - Filter unsafe URL schemes (`javascript:`, `data:`, `vbscript:`) from `media_urls` during import while preserving `https://`, `http://`, and single-slash relative paths `/...`.
    - Add unit tests in `backend/client_hub/tests.py` covering:
      - `--validate-only` catches forbidden `passwordHash` in `users` export and exits with `CommandError` without persisting rows.
      - Preflight counts duplicate IDs, email-only staged leads, and stripped unsafe `media_urls` accurately.
      - Clean multi-kind HomeRefix export fixture imports cleanly with idempotent second pass (`skipped` / `updated`, zero duplicates).

    AVOID: Printing customer phone numbers, emails, or raw secret field values into audit logs or `--report-file`.
    USE: Existing `ingest_client_inquiry`, `upsert_directory_user`, and `find_forbidden_secret_keys`.
  </action>
  <verify>backend\venv\Scripts\python.exe backend\manage.py test client_hub --verbosity=2</verify>
  <done>`import_client_data --validate-only` catches credential keys, duplicates, and unsafe media URLs before writing, and repeated imports produce zero duplicate records.</done>
</task>

<task type="auto">
  <name>Publish HomeRefix import and live-sync integration runbook</name>
  <files>
    docs/homerefix-import-runbook.md
  </files>
  <action>
    Create `docs/homerefix-import-runbook.md` (internal ops doc — keep clear and concise):
    - Exact step-by-step sequence:
      1. Confirm which local HomeRefix repo/export directory is the canonical production source (do not assume among multiple folders).
      2. Export JSON snapshots (`enquiries`, `pricing`, `users`, `tolet`, `gallery`) stripping any password/session/token columns.
      3. Run `bootstrap_client_workspace --dry-run`, then apply with `--issue-key` and store `api_key` + `hmac_secret` in the website's server-side environment only.
      4. Run `import_client_data --validate-only` then `--dry-run` then live apply in order: `pricing` -> `users` -> `tolet` -> `gallery` -> `enquiries`.
      5. Verify counts inside Bharath App `/connected-sites/homerefix` and sample leads inside `/opportunities`.
      6. Live website server-to-server integration contract (`X-Client-Key`, `X-Client-Timestamp`, `X-Client-Signature`, `Idempotency-Key`, ETag/304 caching on `/sync/homerefix/pricing-catalog/` and `/sync/homerefix/listings/`, optional HTTPS webhook revalidation).
      7. Bluehost VPS reminders (referencing `plugins/bharath-bluehost-vps/rules/AGENTS.md`: `EnvironmentFile` / `source .env`, `CLIENT_HUB_ENCRYPTION_KEY`, no raw keys in Git).
    - Do not embed real secrets, tokens, or personal phone numbers.
  </action>
  <verify>Test-Path docs/homerefix-import-runbook.md; Select-String -Path docs/homerefix-import-runbook.md -Pattern 'bootstrap_client_workspace|import_client_data|X-Client-Signature|CLIENT_HUB_ENCRYPTION_KEY'</verify>
  <done>Runbook exists with exact command order, HMAC header contract, validation order, and zero hardcoded secrets.</done>
</task>

## Must-Haves
After all tasks complete, verify:
- [ ] `bootstrap_client_workspace` provisions `homerefix` idempotently with zero secret leakage.
- [ ] `import_client_data --validate-only` rejects credential keys and unsafe `media_urls` before writing.
- [ ] Runbook clearly maps the HomeRefix export -> dry-run -> live apply -> HMAC sync sequence.

## Success Criteria
- [ ] All tasks verified passing.
- [ ] `backend\venv\Scripts\python.exe backend\manage.py test client_hub --verbosity=2` passes with 0 failures.
- [ ] `makemigrations --check --dry-run` reports no pending model changes.
