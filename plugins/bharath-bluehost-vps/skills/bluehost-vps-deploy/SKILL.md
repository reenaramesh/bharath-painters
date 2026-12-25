---
name: bluehost-vps-deploy
description: >-
  Provision, configure, deploy, and troubleshoot the Bharath Painters Django + React
  application on a Bluehost VPS (unmanaged Ubuntu/Debian/AlmaLinux with Nginx, or
  Managed WHM/cPanel with EasyApache). Use whenever the user asks to configure
  Bluehost, push updates to their Bluehost VPS, check VPS health/logs, set up SSL,
  or troubleshoot production startup checks.
---

# Bluehost VPS Deployment Skill (`bharath-bluehost-vps`)

Use this skill to manage the end-to-end Bluehost VPS lifecycle for **Bharath Painters** while preserving every production security and build check in the codebase.

## Included Templates & Scripts

- **Connection config example**: [env.bluehost.example](./resources/env.bluehost.example) -> copy to `<repo-root>/.env.bluehost` (gitignored by `.env.*`).
- **Backend `.env` template**: [backend.env.template](./resources/backend.env.template) -> `/var/www/bharath-painters/app/backend/.env`.
- **Frontend `.env.production` template**: [frontend.env.template](./resources/frontend.env.template) -> `/var/www/bharath-painters/app/frontend/.env.production`.
- **Systemd services**:
  - [bharath-backend.service](./resources/bharath-backend.service) -> `/etc/systemd/system/bharath-backend.service`
  - [bharath-email-worker.service](./resources/bharath-email-worker.service) -> `/etc/systemd/system/bharath-email-worker.service` (keep disabled until `AUTH_EMAIL_ENABLED=true` is authorized)
- **Reverse-proxy configs**:
  - **Unmanaged Linux VPS (Nginx)**: [nginx-bharath.conf](./resources/nginx-bharath.conf)
  - **Managed WHM/cPanel VPS (Apache)**: [apache-cpanel-vhost.conf](./resources/apache-cpanel-vhost.conf)
- **Automation scripts**:
  - [bootstrap-vps.sh](./scripts/bootstrap-vps.sh) — First-time package, Python 3.12 (for Django 5.2 on AlmaLinux), PostgreSQL/Redis, `bharath` service user, 2 GB swapfile, virtualenv, and analytics cron setup on the VPS.
  - [setup-cpanel-vhost.sh](./scripts/setup-cpanel-vhost.sh) — One-command WHM/cPanel installer (creates/attaches the domain in cPanel, creates PostgreSQL DB & secrets, installs `bharath-backend.service`, installs EasyApache 4 userdata includes, runs AutoSSL, and triggers `deploy-update.sh`).
  - [deploy-update.sh](./scripts/deploy-update.sh) — Server-side backup + `git pull` + `check --deploy` + `migrate` + `collectstatic` + `npm run build` + cPanel DocumentRoot sync + service reload.
  - [push-to-bluehost.ps1](./scripts/push-to-bluehost.ps1) — Windows SSH helper to trigger `status`, `check`, `logs`, or `deploy` from Antigravity.

---

## Workflow 1: Configure Local `.env.bluehost`

1. Check if `<repo-root>/.env.bluehost` exists.
2. If missing, ask the user for:
   - **VPS IP / Hostname** (`BLUEHOST_SSH_HOST`)
   - **SSH User & Key/Port** (default `root`, port `22`, key-based SSH auth required for non-interactive commands)
   - **Public HTTPS Domain** (`BLUEHOST_DOMAIN`, e.g., `bharathpainters.in` — raw IP addresses are rejected by `frontend/src/utils/productionEnvironment.js` and `backend/accounts/checks.py`).
     - **If the final domain is NOT confirmed yet**: Use `<vps-ip-with-dashes>.sslip.io` (for example, VPS IP `162.241.120.45` -> `162-241-120-45.sslip.io`, omitting `www.`). It resolves to the VPS IP automatically with zero DNS setup, passes both Django and Vite HTTPS domain validators, and supports a real Let's Encrypt SSL certificate (`certbot --nginx -d 162-241-120-45.sslip.io`).
   - **VPS Mode**: Unmanaged Nginx (`BLUEHOST_WEB_SERVICE=nginx`) vs. WHM/cPanel Apache (`BLUEHOST_WEB_SERVICE=httpd`)
3. Write `<repo-root>/.env.bluehost` from [env.bluehost.example](./resources/env.bluehost.example). Never commit `.env.bluehost`.

---

## Pre-Domain Cutover Checklist (When Final Domain Is Confirmed Later)

When migrating from a temporary `<ip>.sslip.io` (or staging subdomain) to the final confirmed domain:
1. Point final domain DNS `A` records (`@` and `www`) to the Bluehost VPS IP.
2. Update `DJANGO_ALLOWED_HOSTS`, `BHARATH_PUBLIC_BACKEND_URL`, `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `DEFAULT_FROM_EMAIL` in `/var/www/bharath-painters/app/backend/.env` (keep `DJANGO_SECRET_KEY` and `DATABASE_URL` unchanged).
3. Update `VITE_API_URL=https://<final-domain>/api` in `/var/www/bharath-painters/app/frontend/.env.production` and run `npm run build`.
4. Update Nginx `server_name <final-domain> www.<final-domain>;` (or cPanel domain vhost) and issue SSL via `certbot --nginx -d <final-domain> -d www.<final-domain>`.
5. Regenerate stored `bharath_qr` PNGs on any business accounts created during staging (`accounts.utils.generate_bharath_qr`), since static `user.bharath_qr` files encode `BHARATH_PUBLIC_BACKEND_URL` at creation time.

---

## Workflow 2: First-Time Bluehost VPS Provisioning

1. Ensure the domain's DNS `A` records (`@` and `www`) point to the Bluehost VPS IP.
2. Ensure all desired local code (including any new migrations and `plugins/bharath-bluehost-vps`) is committed and pushed to `origin/main`.
3. Copy and run [bootstrap-vps.sh](./scripts/bootstrap-vps.sh) on the VPS as `root` (note: outbound `ssh`/`scp` commands in `run_command` require `BypassSandbox: true`).
4. Create the PostgreSQL role and database:
   ```bash
   sudo -u postgres psql -c "CREATE USER bharath_user WITH PASSWORD 'STRONG_DB_PASSWORD';"
   sudo -u postgres psql -c "CREATE DATABASE bharath_db OWNER bharath_user;"
   ```
5. Generate secrets on the VPS (never hardcode or commit them):
   ```bash
   /var/www/bharath-painters/app/backend/venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))"
   /var/www/bharath-painters/app/backend/venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
6. Install `/var/www/bharath-painters/app/backend/.env` (`chmod 600`) from [backend.env.template](./resources/backend.env.template) and `/var/www/bharath-painters/app/frontend/.env.production` from [frontend.env.template](./resources/frontend.env.template), replacing `__DOMAIN__` and secrets.
7. Install [bharath-backend.service](./resources/bharath-backend.service) (adjust `User=`/`Group=` to `apache` or `nginx` if bootstrap reported RHEL/AlmaLinux), then install either:
   - [nginx-bharath.conf](./resources/nginx-bharath.conf) + `certbot --nginx -d <domain> -d www.<domain>`, **OR**
   - [apache-cpanel-vhost.conf](./resources/apache-cpanel-vhost.conf) under `/etc/apache2/conf.d/userdata/ssl/2_4/<cpanel_user>/<domain>/bharath.conf` + AutoSSL in WHM + `/scripts/rebuildhttpdconf && /scripts/restartsrv_httpd`.
8. Run [deploy-update.sh](./scripts/deploy-update.sh) once on the VPS to execute initial migrations, `collectstatic`, `npm run build`, and service startup.

---

## Workflow 3: Push Updates & Monitor from Antigravity

Once `.env.bluehost` and SSH key auth are set up:

1. **Commit & push to GitHub** (`git push origin main`).
2. **Pre-flight check on VPS** (run via `run_command` with `BypassSandbox: true`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/push-to-bluehost.ps1 -Action status
   ```
3. **Deploy latest `origin/main` to Bluehost VPS**:
   ```powershell
   powershell -ExecutionPolicy Bypass -File plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/push-to-bluehost.ps1 -Action deploy
   ```
4. **Verify deployment & inspect logs**:
   ```powershell
   powershell -ExecutionPolicy Bypass -File plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/push-to-bluehost.ps1 -Action check
   powershell -ExecutionPolicy Bypass -File plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/push-to-bluehost.ps1 -Action logs
   ```

---

## Post-Deploy Verification Checklist

- `https://<domain>/` loads the React SPA and deep routes (`/login`, `/forgot-password`, `/verify-email`) return `200` with `Cache-Control: no-store`.
- `https://<domain>/media/work_photos/test.jpg` returns **`404`** (verifying private work photos are not exposed by Nginx/Apache).
- `manage.py check --deploy --fail-level ERROR` and `manage.py check_auth_infrastructure` pass with zero errors.
- `journalctl -u bharath-backend` logs only `IP METHOD STATUS DURATION` (no URL paths or query tokens).

## Rollback Procedure

1. Keep `AUTH_EMAIL_ENABLED=false` and stop `bharath-email-worker` if active.
2. On the VPS (`cd /var/www/bharath-painters/app`), checkout the previous known-good commit (`git checkout <prev-sha>`), rebuild frontend (`cd frontend && npm ci && npm run build`), re-collect static files (`cd ../backend && set -a && . ./.env && set +a && ./venv/bin/python manage.py collectstatic --noinput`), and `systemctl restart bharath-backend`.
3. Pre-deploy PostgreSQL custom dumps are stored in `/var/lib/bharath-painters/backups/`; never restore over a live production database without first testing into a separate disposable database (`pg_restore --list`).
