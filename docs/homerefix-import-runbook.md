# HomeRefix → Bharath App CRM Import & Live Sync Runbook

Internal operations guide for connecting **HomeRefix Premium** (`D:\projects\HomeRefix-Premium`, `homerefix.in`) to **Bharath Painters Application** (`client_hub` CRM backend).

## 1. Source Repo Confirmation
- **Canonical live website repo:** `D:\projects\HomeRefix-Premium` (Next.js App Router, Node.js 24, SQLite `.data/homerefix.sqlite` locally / MySQL in Hostinger production).
- **Never commit or copy:** `.env.local`, `.data/admin-access.txt`, password hashes, session tokens, or API/HMAC secrets.

## 2. Export Non-Credential JSON Snapshots
Export JSON files into a temporary directory outside Git (e.g. `tmp/homerefix-export/`):
1. `pricing.json` — `{ "catalog": <pricing_catalog JSON>, "revision": <int> }`
2. `users.json` — non-credential community member profiles (`id`, `name`, `email`, `phone`, `role`, `status`, `emailVerified`, `createdAt`). **Strip `passwordHash`, sessions, reset tokens, and cookies.**
3. `tolet.json` — property/to-let listings (`id`, `title`, `slug`, `status`, `locality`, `propertyType`, `memberId`, `photos`, `evidence`, remaining metadata).
4. `gallery.json` — `src/data/real-gallery-items.json` (`id`, `src`, `title`, `category`, `service`, `locality`).
5. `enquiries.json` — enquiries (`id`, `name`, `phone`, `email`, `service`, `propertyType`, `carpetArea`, `locality`, `source`, `status`, `estimatedBudget`, `preferredDate`, `timeWindow`, `notes`, `calculatorScope`, `selectedShades`, `attribution`, `createdAt`).

## 3. Provision Workspace (`bootstrap_client_workspace`)
```powershell
# Preview first (rolls back)
backend\venv\Scripts\python.exe backend\manage.py bootstrap_client_workspace `
  --slug homerefix --name "HomeRefix" --owner-mobile <CONTRACTOR_MOBILE> `
  --domain homerefix.in --email myservicesind@gmail.com --whatsapp +919742839992 --dry-run

# Apply & issue one-time server credentials
backend\venv\Scripts\python.exe backend\manage.py bootstrap_client_workspace `
  --slug homerefix --name "HomeRefix" --owner-mobile <CONTRACTOR_MOBILE> `
  --domain homerefix.in --email myservicesind@gmail.com --whatsapp +919742839992 --issue-key
```
Save the printed `BHARATH_CLIENT_KEY` and `BHARATH_CLIENT_HMAC_SECRET` only in `HomeRefix-Premium/.env.local` (dev) or server environment variables (production).

## 4. Preflight Validate, Dry-Run, and Import
Run in dependency order (`pricing` → `users` → `tolet` → `gallery` → `enquiries`):
```powershell
backend\venv\Scripts\python.exe backend\manage.py import_client_data --client homerefix --kind <KIND> --file <JSON> --validate-only
backend\venv\Scripts\python.exe backend\manage.py import_client_data --client homerefix --kind <KIND> --file <JSON> --dry-run
backend\venv\Scripts\python.exe backend\manage.py import_client_data --client homerefix --kind <KIND> --file <JSON>
```
Re-running is safe and idempotent (`enquiries` deduplicates by `idempotency_key`; `pricing` increments `revision` instead of downgrading).

## 5. Live Server-to-Server Contract
Set these env vars on HomeRefix-Premium:
- `BHARATH_CRM_BASE_URL` (e.g. `https://api.yourdomain.in` — no trailing slash)
- `BHARATH_CLIENT_SLUG=homerefix`
- `BHARATH_CLIENT_KEY=bhc_...`
- `BHARATH_CLIENT_HMAC_SECRET=...`

Every request signs `HMAC-SHA256(secret, "<unix_timestamp>." + raw_body_bytes)`:
- `X-Client-Key`: `<BHARATH_CLIENT_KEY>`
- `X-Client-Timestamp`: `<unix_seconds>` (server enforces ±300s clock skew)
- `X-Client-Signature`: `<hex_hmac_sha256>`
- `Idempotency-Key`: enquiry ID (for `/intake/homerefix/leads/`)

Endpoints:
- `POST /api/client-hub/intake/homerefix/leads/` (`intake:write`)
- `POST /api/client-hub/intake/homerefix/users/` (`users:write` — rejects password/token keys)
- `GET /api/client-hub/sync/homerefix/pricing-catalog/` (`pricing:read`, supports `If-None-Match` / `304`)
- `GET /api/client-hub/sync/homerefix/listings/?type=PROPERTY_LISTING|GALLERY_ITEM` (`listings:read`, published only, strips `internal_evidence`)

## 6. Bluehost VPS Deployment Checklist
- Set `CLIENT_HUB_ENCRYPTION_KEY` in the production `.env` (keeps HMAC/webhook secrets decryptable across `DJANGO_SECRET_KEY` rotations).
- Remember `backend/config/settings.py` skips `load_dotenv()` when `DJANGO_DEBUG=false`; always run `set -a && source .env && set +a` before manual `manage.py` commands over SSH.
- Verify public HTTPS origins only (no raw IPs or non-443 ports) and never store API/HMAC keys in Git.
