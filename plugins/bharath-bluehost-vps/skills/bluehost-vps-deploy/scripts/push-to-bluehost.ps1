param(
    [ValidateSet("status", "check", "deploy", "logs")]
    [string]$Action = "status",
    [string]$EnvFile = ".env.bluehost",
    [switch]$AllowDirtyLocal
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..\..")).Path
$EnvPath = if ([System.IO.Path]::IsPathRooted($EnvFile)) { $EnvFile } else { Join-Path $RepoRoot $EnvFile }

if (-not (Test-Path $EnvPath)) {
    Write-Error "Missing Bluehost config file at '$EnvPath'. Copy plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/resources/env.bluehost.example to .env.bluehost and fill in your VPS details."
    exit 1
}

$Config = @{}
foreach ($rawLine in Get-Content $EnvPath) {
    $line = $rawLine.Trim()
    if (-not $line -or $line.StartsWith("#")) { continue }
    $parts = $line -split "=", 2
    if ($parts.Count -eq 2) {
        $key = $parts[0].Trim()
        $val = $parts[1].Trim().Trim('"').Trim("'")
        $Config[$key] = $val
    }
}

$SshHost = $Config["BLUEHOST_SSH_HOST"]
$SshPort = if ($Config["BLUEHOST_SSH_PORT"]) { $Config["BLUEHOST_SSH_PORT"] } else { "22" }
$SshUser = if ($Config["BLUEHOST_SSH_USER"]) { $Config["BLUEHOST_SSH_USER"] } else { "root" }
$SshKey  = $Config["BLUEHOST_SSH_KEY"]
$AppDir  = if ($Config["BLUEHOST_APP_DIR"]) { $Config["BLUEHOST_APP_DIR"] } else { "/var/www/bharath-painters/app" }
$Branch  = if ($Config["BLUEHOST_BRANCH"]) { $Config["BLUEHOST_BRANCH"] } else { "main" }
$WebSvc  = if ($Config["BLUEHOST_WEB_SERVICE"]) { $Config["BLUEHOST_WEB_SERVICE"] } else { "nginx" }

if (-not $SshHost -or $SshHost -eq "203.0.113.10") {
    Write-Error "Set BLUEHOST_SSH_HOST in '$EnvPath' to your actual Bluehost VPS IP or hostname."
    exit 1
}

if ($Action -eq "deploy" -and -not $AllowDirtyLocal) {
    Push-Location $RepoRoot
    try {
        $dirty = git status --porcelain
        if ($dirty) {
            Write-Warning "Local workspace has uncommitted changes. Only commits pushed to origin/$Branch will reach the VPS."
            Write-Error "Commit and push your changes first, or pass -AllowDirtyLocal to deploy origin/$Branch as-is."
            exit 1
        }
    } finally {
        Pop-Location
    }
}

$SshArgs = @("-p", $SshPort, "-o", "BatchMode=yes", "-o", "ConnectTimeout=15")
if ($SshKey) {
    $SshArgs += @("-i", $SshKey)
}
$Target = "$SshUser@$SshHost"

switch ($Action) {
    "status" {
        $RemoteCmd = "cd '$AppDir' && git log -n 1 --oneline && systemctl is-active bharath-backend '$WebSvc' postgresql && (systemctl is-active redis-server 2>/dev/null || systemctl is-active redis)"
    }
    "check" {
        $RemoteCmd = "cd '$AppDir/backend' && set -a && . ./.env && set +a && ./venv/bin/python manage.py check --deploy --fail-level ERROR && ./venv/bin/python manage.py migrate --check && ./venv/bin/python manage.py check_auth_infrastructure"
    }
    "logs" {
        $RemoteCmd = "journalctl -u bharath-backend -n 60 --no-pager"
    }
    "deploy" {
        $RemoteCmd = "BLUEHOST_APP_DIR='$AppDir' BLUEHOST_BRANCH='$Branch' BLUEHOST_WEB_SERVICE='$WebSvc' bash '$AppDir/plugins/bharath-bluehost-vps/skills/bluehost-vps-deploy/scripts/deploy-update.sh'"
    }
}

Write-Host "==> Running Bluehost VPS action '$Action' on $Target ..."
& ssh @SshArgs $Target $RemoteCmd
if ($LASTEXITCODE -ne 0) {
    Write-Error "SSH command exited with code $LASTEXITCODE."
    exit $LASTEXITCODE
}
