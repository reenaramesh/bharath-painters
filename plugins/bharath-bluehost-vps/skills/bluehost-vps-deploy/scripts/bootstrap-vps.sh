#!/usr/bin/env bash
# First-time Bluehost VPS provisioning for Bharath Painters (AlmaLinux/Rocky cPanel or Ubuntu/Debian)
set -euo pipefail

APP_ROOT="/var/www/bharath-painters"
DATA_ROOT="/var/lib/bharath-painters"
BACKUP_DIR="${DATA_ROOT}/backups"
REPO_URL="${REPO_URL:-https://github.com/reenaramesh/bharath-painters.git}"
BRANCH="${BRANCH:-main}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run bootstrap-vps.sh as root (or via WHM Terminal)." >&2
  exit 1
fi

echo "==> Detecting Linux distribution and installing system dependencies..."
if command -v apt-get >/dev/null 2>&1; then
  OS_FAMILY="debian"
  apt-get update
  apt-get install -y git curl rsync ca-certificates gnupg build-essential \
    python3 python3-venv python3-dev postgresql postgresql-contrib redis-server ufw
  if ! command -v node >/dev/null 2>&1 || [[ "$(node -v | cut -d. -f1 | tr -d 'v')" -lt 20 ]]; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
    apt-get install -y nodejs
  fi
  if ! systemctl is-active --quiet apache2 2>/dev/null && ! systemctl is-active --quiet httpd 2>/dev/null; then
    apt-get install -y nginx certbot python3-certbot-nginx
  else
    echo "Apache/cPanel detected on ports 80/443; skipping standalone Nginx install."
  fi
elif command -v dnf >/dev/null 2>&1; then
  OS_FAMILY="rhel"
  dnf install -y git curl rsync ca-certificates gcc gcc-c++ make \
    postgresql-server postgresql-contrib redis
  # AlmaLinux 9 default python3 is 3.9, while Django 5.2 requires Python >= 3.10.
  if ! dnf install -y python3.12 python3.12-devel 2>/dev/null; then
    dnf install -y python3.11 python3.11-devel
  fi
  if [[ ! -f /var/lib/pgsql/data/PG_VERSION ]]; then
    postgresql-setup --initdb
  fi
  # Replace RHEL default 'ident' with 'md5' on localhost TCP so DATABASE_URL password auth works
  if [[ -f /var/lib/pgsql/data/pg_hba.conf ]]; then
    sed -i -E 's/^(host\s+all\s+all\s+127\.0\.0\.1\/32\s+)ident/\1md5/' /var/lib/pgsql/data/pg_hba.conf
    sed -i -E 's/^(host\s+all\s+all\s+::1\/128\s+)ident/\1md5/' /var/lib/pgsql/data/pg_hba.conf
  fi
  if ! command -v node >/dev/null 2>&1 || [[ "$(node -v | cut -d. -f1 | tr -d 'v')" -lt 20 ]]; then
    curl -fsSL https://rpm.nodesource.com/setup_22.x | bash -
    dnf install -y nodejs
  fi
  if ! systemctl is-active --quiet httpd 2>/dev/null; then
    dnf install -y nginx certbot python3-certbot-nginx
  else
    echo "WHM/cPanel httpd detected on ports 80/443; skipping standalone Nginx install."
    setsebool -P httpd_can_network_connect 1 2>/dev/null || true
  fi
else
  echo "Unsupported package manager. Install Python 3.11+, Node 22+, PostgreSQL, Redis, and rsync manually." >&2
  exit 1
fi

PYTHON_BIN=""
for candidate in python3.12 python3.11 python3.10 python3; do
  if command -v "${candidate}" >/dev/null 2>&1; then
    if "${candidate}" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      PYTHON_BIN="$(command -v "${candidate}")"
      break
    fi
  fi
done
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "Python >= 3.10 is required for Django 5.2, but none was found." >&2
  exit 1
fi
echo "    Selected Python interpreter: ${PYTHON_BIN} ($(${PYTHON_BIN} --version))"

echo "==> Ensuring dedicated 'bharath' system user exists..."
if ! id bharath >/dev/null 2>&1; then
  NOLOGIN_BIN="$(command -v nologin || echo /sbin/nologin)"
  useradd --system --home-dir "${DATA_ROOT}" --no-create-home --shell "${NOLOGIN_BIN}" bharath
fi

echo "==> Ensuring 2 GB swapfile exists (prevents OOM during Vite builds)..."
CURRENT_SWAP_MB="$(free -m | awk '/^Swap:/ {print $2}')"
if [[ "${CURRENT_SWAP_MB:-0}" -lt 1500 ]] && [[ ! -f /swapfile ]]; then
  if fallocate -l 2G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none; then
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    if ! grep -q '^/swapfile ' /etc/fstab; then
      echo '/swapfile none swap sw 0 0' >> /etc/fstab
    fi
    sysctl -w vm.swappiness=10 >/dev/null || true
    echo 'vm.swappiness=10' > /etc/sysctl.d/99-bharath-swap.conf
  else
    rm -f /swapfile
    echo "Swap creation skipped (container/filesystem restriction)."
  fi
fi

echo "==> Enabling PostgreSQL and Redis..."
systemctl enable --now postgresql
systemctl reload postgresql || true
for REDIS_CONF in /etc/redis/redis.conf /etc/redis.conf; do
  if [[ -f "${REDIS_CONF}" ]] && ! grep -q '^maxmemory ' "${REDIS_CONF}"; then
    printf '\nmaxmemory 128mb\nmaxmemory-policy noeviction\n' >> "${REDIS_CONF}"
  fi
done
if systemctl list-unit-files | grep -q '^redis-server\.service'; then
  systemctl enable --now redis-server
  systemctl restart redis-server
else
  systemctl enable --now redis
  systemctl restart redis
fi

echo "==> Creating persistent directories..."
mkdir -p "${APP_ROOT}" "${DATA_ROOT}/media" "${DATA_ROOT}/private_catalogues" "${BACKUP_DIR}"
chmod 755 "${APP_ROOT}" "${DATA_ROOT}" "${DATA_ROOT}/media"
chmod 700 "${DATA_ROOT}/private_catalogues" "${BACKUP_DIR}"
chown -R bharath:bharath "${DATA_ROOT}/media" "${DATA_ROOT}/private_catalogues"

if [[ ! -d "${APP_ROOT}/app/.git" ]]; then
  echo "==> Cloning repository (${BRANCH}, shallow depth 1)..."
  git clone --depth 1 --branch "${BRANCH}" "${REPO_URL}" "${APP_ROOT}/app"
fi
chmod -R a+rX "${APP_ROOT}/app"

echo "==> Setting up Python virtualenv with ${PYTHON_BIN}..."
cd "${APP_ROOT}/app/backend"
if [[ ! -x "./venv/bin/python" ]] || ! ./venv/bin/python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
  rm -rf venv
  "${PYTHON_BIN}" -m venv venv
fi
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

CRON_FILE="/etc/cron.d/bharath-analytics-cleanup"
cat > "${CRON_FILE}" <<EOF
0 3 * * * root cd ${APP_ROOT}/app/backend && set -a && [ -f ./.env ] && . ./.env && set +a && ./venv/bin/python manage.py cleanup_application_analytics >> /var/log/bharath-analytics-cleanup.log 2>&1
EOF
chmod 644 "${CRON_FILE}"

echo "==> Bootstrap complete (${OS_FAMILY})."
if [[ -x /usr/local/cpanel/cpanel ]]; then
  echo "WHM/cPanel detected! Run next:"
  echo "  bash ${APP_ROOT}/app/plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/setup-cpanel-vhost.sh --domain 129-121-187-230.sslip.io"
fi
