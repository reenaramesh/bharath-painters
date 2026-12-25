#!/usr/bin/env bash
# Server-side safe deployment update script for Bharath Painters on Bluehost VPS
set -euo pipefail

APP_DIR="${BLUEHOST_APP_DIR:-/var/www/bharath-painters/app}"
BRANCH="${BLUEHOST_BRANCH:-main}"
WEB_SERVICE="${BLUEHOST_WEB_SERVICE:-httpd}"
BACKUP_DIR="/var/lib/bharath-painters/backups"
CPANEL_ENV="/var/lib/bharath-painters/cpanel-target.env"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"

if [[ ! -d "${APP_DIR}/.git" ]]; then
  echo "Repository not found at ${APP_DIR}" >&2
  exit 1
fi

if [[ ! -f "${APP_DIR}/backend/.env" ]]; then
  echo "Missing ${APP_DIR}/backend/.env. Run setup-cpanel-vhost.sh or configure backend/.env first." >&2
  exit 1
fi

if [[ ! -f "${APP_DIR}/frontend/.env.production" ]]; then
  echo "Missing ${APP_DIR}/frontend/.env.production. Configure VITE_API_URL first." >&2
  exit 1
fi

echo "==> [1/7] Loading backend environment..."
set -a
# shellcheck disable=SC1091
source "${APP_DIR}/backend/.env"
set +a

echo "==> [2/7] Backing up PostgreSQL database before code/migration update..."
mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"
if command -v pg_dump >/dev/null 2>&1 && [[ -n "${DATABASE_URL:-}" ]]; then
  DUMP_PATH="${BACKUP_DIR}/bharath-predeploy-${TIMESTAMP}.dump"
  pg_dump --dbname="${DATABASE_URL}" --format=custom --no-owner --no-acl --file="${DUMP_PATH}"
  chmod 600 "${DUMP_PATH}"
  echo "    Saved DB backup to ${DUMP_PATH}"
fi

echo "==> [3/7] Fetching latest ${BRANCH} from origin..."
cd "${APP_DIR}"
PREV_COMMIT="$(git rev-parse --short HEAD)"
git fetch origin "${BRANCH}"
git checkout "${BRANCH}"
git pull --ff-only origin "${BRANCH}"
NEW_COMMIT="$(git rev-parse --short HEAD)"
echo "    Updated git checkout: ${PREV_COMMIT} -> ${NEW_COMMIT}"

echo "==> [4/7] Updating backend dependencies, running checks, migrations, and collectstatic..."
cd "${APP_DIR}/backend"
./venv/bin/pip install -r requirements.txt
./venv/bin/python manage.py check --deploy --fail-level ERROR
./venv/bin/python manage.py check_auth_infrastructure
./venv/bin/python manage.py migrate --noinput
./venv/bin/python manage.py collectstatic --noinput

echo "==> [5/7] Building production React frontend (capped V8 heap for 2 GB RAM VPS)..."
cd "${APP_DIR}/frontend"
npm ci --no-audit --no-fund
NODE_OPTIONS="--max-old-space-size=1024" npm run build

if [[ -f "${CPANEL_ENV}" ]]; then
  # shellcheck disable=SC1090
  source "${CPANEL_ENV}"
  if [[ -n "${CPANEL_DOCROOT:-}" && -d "${CPANEL_DOCROOT}" && -n "${CPANEL_USER:-}" ]]; then
    echo "==> [6/7] Syncing React dist/ into cPanel DocumentRoot (${CPANEL_DOCROOT})..."
    rsync -a --delete --exclude '.well-known' --exclude 'cgi-bin' "${APP_DIR}/frontend/dist/" "${CPANEL_DOCROOT}/"
    cat > "${CPANEL_DOCROOT}/.htaccess" <<'HTEOF'
<IfModule mod_rewrite.c>
  RewriteEngine On
  RewriteBase /
  RewriteRule ^index\.html$ - [L]
  RewriteCond %{REQUEST_URI} !^/(api|admin|static|media|\.well-known)(/|$)
  RewriteCond %{REQUEST_FILENAME} !-f
  RewriteCond %{REQUEST_FILENAME} !-d
  RewriteRule . /index.html [L]
</IfModule>
HTEOF
    chown -R "${CPANEL_USER}:${CPANEL_USER}" "${CPANEL_DOCROOT}"
  fi
else
  echo "==> [6/7] Standalone Nginx mode (serving frontend/dist directly)."
  chmod -R a+rX "${APP_DIR}/frontend/dist"
fi

echo "==> [7/7] Restarting services..."
systemctl restart bharath-backend
if systemctl is-enabled --quiet bharath-email-worker 2>/dev/null; then
  systemctl restart bharath-email-worker
fi

if [[ "${WEB_SERVICE}" == "httpd" ]]; then
  if [[ -x /scripts/restartsrv_httpd ]]; then
    /scripts/restartsrv_httpd
  else
    systemctl reload httpd
  fi
else
  nginx -t
  systemctl reload nginx
fi

systemctl is-active --quiet bharath-backend
echo "==> Deploy succeeded (${NEW_COMMIT}). bharath-backend and ${WEB_SERVICE} are active."
