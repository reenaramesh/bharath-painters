#!/usr/bin/env bash
# Automated Bluehost WHM / cPanel installer for Bharath Painters
# Usage: bash setup-cpanel-vhost.sh --domain 129-121-187-230.sslip.io [--cpanel-user <user>]
set -euo pipefail

APP_DIR="/var/www/bharath-painters/app"
DATA_ROOT="/var/lib/bharath-painters"
CPANEL_ENV="${DATA_ROOT}/cpanel-target.env"
DOMAIN="129-121-187-230.sslip.io"
CPANEL_USER=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --domain)
      DOMAIN="$2"
      shift 2
      ;;
    --cpanel-user)
      CPANEL_USER="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run setup-cpanel-vhost.sh as root (SSH root@129.121.187.230 or WHM -> Terminal)." >&2
  exit 1
fi

if [[ ! -x /usr/local/cpanel/bin/whmapi1 ]]; then
  echo "WHM/cPanel whmapi1 not found on this server." >&2
  exit 1
fi

echo "==> [1/6] Resolving cPanel account and DocumentRoot for ${DOMAIN}..."
DOCROOT="$(/usr/local/cpanel/bin/whmapi1 domainuserdata domain="${DOMAIN}" 2>/dev/null | awk '/documentroot:/ {print $2; exit}' || true)"
DETECTED_USER="$(/usr/local/cpanel/bin/whmapi1 domainuserdata domain="${DOMAIN}" 2>/dev/null | awk '/^\s*user:/ {print $2; exit}' || true)"

if [[ -n "${DETECTED_USER}" && -n "${DOCROOT}" ]]; then
  CPANEL_USER="${DETECTED_USER}"
  echo "    Found existing cPanel domain ${DOMAIN} (user: ${CPANEL_USER}, docroot: ${DOCROOT})"
else
  if [[ -z "${CPANEL_USER}" ]]; then
    CPANEL_USER="$(/usr/local/cpanel/bin/whmapi1 listaccts 2>/dev/null | awk '/^\s*user:/ {print $2; exit}' || true)"
  fi

  if [[ -z "${CPANEL_USER}" ]]; then
    CPANEL_USER="bharathapp"
    ACCT_PASS="$("${APP_DIR}/backend/venv/bin/python" -c 'import secrets; print(secrets.token_urlsafe(18) + "Aa1!")')"
    echo "    No cPanel account exists yet; creating cPanel account '${CPANEL_USER}' for ${DOMAIN}..."
    /usr/local/cpanel/bin/whmapi1 set_tweaksetting key=allowunregistereddomains value=1 >/dev/null || true
    /usr/local/cpanel/bin/whmapi1 createacct username="${CPANEL_USER}" domain="${DOMAIN}" password="${ACCT_PASS}" contactemail="support@bharathpainters.in" >/dev/null
  else
    echo "    Attaching ${DOMAIN} to existing cPanel user '${CPANEL_USER}'..."
    /usr/local/cpanel/bin/whmapi1 set_tweaksetting key=allowunregistereddomains value=1 >/dev/null || true
    SUB_LABEL="bp$(date +%H%M%S)"
    uapi --user="${CPANEL_USER}" DomainInfo list_domains >/dev/null 2>&1 || true
    cpapi2 --user="${CPANEL_USER}" AddonDomain addaddondomain dir="${DOMAIN}" newdomain="${DOMAIN}" subdomain="${SUB_LABEL}" >/dev/null
  fi

  DOCROOT="$(/usr/local/cpanel/bin/whmapi1 domainuserdata domain="${DOMAIN}" | awk '/documentroot:/ {print $2; exit}')"
  if [[ -z "${DOCROOT}" ]]; then
    echo "Could not resolve DocumentRoot for ${DOMAIN}. Add '${DOMAIN}' in cPanel -> Domains and re-run." >&2
    exit 1
  fi
  echo "    Configured cPanel domain ${DOMAIN} (user: ${CPANEL_USER}, docroot: ${DOCROOT})"
fi

cat > "${CPANEL_ENV}" <<EOF
CPANEL_USER=${CPANEL_USER}
CPANEL_DOMAIN=${DOMAIN}
CPANEL_DOCROOT=${DOCROOT}
EOF
chmod 600 "${CPANEL_ENV}"

echo "==> [2/6] Provisioning PostgreSQL user and database..."
DB_PASS="$("${APP_DIR}/backend/venv/bin/python" -c 'import secrets, string; alphabet = string.ascii_letters + string.digits; print("".join(secrets.choice(alphabet) for _ in range(32)))')"
if [[ -f "${APP_DIR}/backend/.env" ]]; then
  EXISTING_DB_URL="$(grep -E '^DATABASE_URL=' "${APP_DIR}/backend/.env" | cut -d= -f2- || true)"
else
  EXISTING_DB_URL=""
fi

if [[ -z "${EXISTING_DB_URL}" ]]; then
  su - postgres -c "psql -tc \"SELECT 1 FROM pg_roles WHERE rolname='bharath_user'\" | grep -q 1 || psql -c \"CREATE USER bharath_user WITH PASSWORD '${DB_PASS}';\""
  su - postgres -c "psql -c \"ALTER USER bharath_user WITH PASSWORD '${DB_PASS}';\""
  su - postgres -c "psql -tc \"SELECT 1 FROM pg_database WHERE datname='bharath_db'\" | grep -q 1 || psql -c \"CREATE DATABASE bharath_db OWNER bharath_user;\""
fi

echo "==> [3/6] Generating backend/.env and frontend/.env.production for ${DOMAIN}..."
DOT_COUNT="$(awk -F. '{print NF-1}' <<< "${DOMAIN}")"
if [[ "${DOMAIN}" == *.sslip.io || "${DOT_COUNT}" -ge 2 ]]; then
  ALLOWED_HOSTS="${DOMAIN}"
  ORIGINS="https://${DOMAIN}"
else
  ALLOWED_HOSTS="${DOMAIN},www.${DOMAIN}"
  ORIGINS="https://${DOMAIN},https://www.${DOMAIN}"
fi

if [[ ! -f "${APP_DIR}/backend/.env" ]]; then
  SECRET_KEY="$("${APP_DIR}/backend/venv/bin/python" -c 'import secrets; print(secrets.token_urlsafe(50))')"
  FERNET_KEY="$("${APP_DIR}/backend/venv/bin/python" -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
  cat > "${APP_DIR}/backend/.env" <<EOF
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_ALLOWED_HOSTS=${ALLOWED_HOSTS}
DATABASE_URL=postgresql://bharath_user:${DB_PASS}@127.0.0.1:5432/bharath_db
BHARATH_PUBLIC_BACKEND_URL=https://${DOMAIN}
FRONTEND_URL=https://${DOMAIN}
CORS_ALLOWED_ORIGINS=${ORIGINS}
CSRF_TRUSTED_ORIGINS=${ORIGINS}
DJANGO_MEDIA_ROOT=/var/lib/bharath-painters/media
PRIVATE_CATALOGUE_ROOT=/var/lib/bharath-painters/private_catalogues
DJANGO_CACHE_BACKEND=django.core.cache.backends.redis.RedisCache
DJANGO_CACHE_LOCATION=redis://127.0.0.1:6379/0
DJANGO_CACHE_TIMEOUT=300
AUTH_TRUSTED_PROXY_CIDRS=127.0.0.1/32
AUTH_EMAIL_ENABLED=false
PASSWORD_RECOVERY_DELIVERY_MODE=queued
EMAIL_PROVIDER=BREVO
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
BREVO_SANDBOX=false
BREVO_LIVE_ENABLED=false
EMAIL_SETUP_ENCRYPTION_KEY=${FERNET_KEY}
DEFAULT_FROM_EMAIL="Bharath Painters <no-reply@bharathpainters.in>"
EMAIL_TIMEOUT=15
LEGAL_OPERATOR_NAME=Bharath Painters
LEGAL_OPERATOR_ADDRESS=India
LEGAL_CONTACT_EMAIL=support@bharathpainters.in
JWT_ACCESS_MINUTES=30
JWT_REFRESH_DAYS=7
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
APPLICATION_ANALYTICS_RETENTION_DAYS=90
EOF
fi
chown root:bharath "${APP_DIR}/backend/.env"
chmod 640 "${APP_DIR}/backend/.env"

cat > "${APP_DIR}/frontend/.env.production" <<EOF
VITE_API_URL=https://${DOMAIN}/api
EOF

echo "==> [4/6] Installing systemd unit bharath-backend.service..."
cp "${APP_DIR}/plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/resources/bharath-backend.service" /etc/systemd/system/bharath-backend.service
systemctl daemon-reload
systemctl enable bharath-backend

echo "==> [5/6] Installing EasyApache 4 VirtualHost includes and triggering AutoSSL..."
VHOST_TEMPLATE="${APP_DIR}/plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/resources/apache-cpanel-vhost.conf"
for PROTO_DIR in std ssl; do
  INCLUDE_DIR="/etc/apache2/conf.d/userdata/${PROTO_DIR}/2_4/${CPANEL_USER}/${DOMAIN}"
  mkdir -p "${INCLUDE_DIR}"
  cp "${VHOST_TEMPLATE}" "${INCLUDE_DIR}/bharath.conf"
done

/scripts/ensure_vhost_includes --all-users
/scripts/rebuildhttpdconf
/scripts/restartsrv_httpd
/usr/local/cpanel/bin/autossl_check --user="${CPANEL_USER}" || true

echo "==> [6/6] Running initial deployment (migrations, staticfiles, React build, docroot sync, Gunicorn start)..."
BLUEHOST_APP_DIR="${APP_DIR}" BLUEHOST_WEB_SERVICE="httpd" bash "${APP_DIR}/plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/deploy-update.sh"

echo "================================================================="
echo "Bharath Painters is deployed on your Bluehost cPanel VPS!"
echo "URL: https://${DOMAIN}"
echo "Admin: https://${DOMAIN}/admin/"
echo "================================================================="
