#Requires -Version 5.1
param(
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
if (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
    $PSNativeCommandUseErrorActionPreference = $false
}
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$LogDir = Join-Path $Root "scripts\logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir ("deploy-{0:yyyyMMdd-HHmmss}.log" -f (Get-Date))

function Write-Log {
    param([string]$Message, [string]$Color = "White")
    $line = "[{0:HH:mm:ss}] {1}" -f (Get-Date), $Message
    Write-Host $line -ForegroundColor $Color
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
}

function Invoke-External {
    param(
        [string]$StepName,
        [scriptblock]$Command,
        [switch]$Stream
    )
    Write-Log ">> $StepName" Cyan
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        if ($Stream) {
            & $Command 2>&1 | ForEach-Object {
                $s = if ($_ -is [System.Management.Automation.ErrorRecord]) {
                    $_.Exception.Message
                } else {
                    $_.ToString()
                }
                if (-not $s) { return }
                Write-Host "    $s" -ForegroundColor DarkGray
                Add-Content -Path $LogFile -Value $s -Encoding UTF8
            }
        } else {
            $output = & $Command 2>&1
            if ($output) {
                $text = ($output | ForEach-Object {
                    if ($_ -is [System.Management.Automation.ErrorRecord]) { $_.Exception.Message } else { $_ }
                } | Out-String).Trim()
                Write-Log $text DarkGray
                Add-Content -Path $LogFile -Value $text -Encoding UTF8
            }
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Write-Log "FAILED: $StepName (exit $code)" Red
        Write-Log "See log: $LogFile" Yellow
        exit $code
    }
    Write-Log "OK: $StepName" Green
}

$DeployEnv = Join-Path $Root "deploy.env"
if (-not (Test-Path $DeployEnv)) {
    Write-Error "Missing deploy.env. Copy deploy.env.example to deploy.env"
}
Get-Content $DeployEnv | ForEach-Object {
    if ($_ -match '^\s*#' -or $_ -match '^\s*$') { return }
    $kv = $_ -split '=', 2
    if ($kv.Count -eq 2) {
        Set-Item -Path "env:$($kv[0].Trim())" -Value $kv[1].Trim()
    }
}

$Host_ = $env:DEPLOY_HOST
$User = $env:DEPLOY_USER
$RemotePath = $env:DEPLOY_PATH
$SshKey = $env:DEPLOY_SSH_KEY

if (-not $Host_ -or -not $User -or -not $RemotePath) {
    Write-Error "deploy.env needs DEPLOY_HOST, DEPLOY_USER, DEPLOY_PATH"
}

if (-not $SshKey) {
    $defaultKey = Join-Path $env:USERPROFILE ".ssh\id_ed25519"
    if (Test-Path $defaultKey) { $SshKey = $defaultKey }
}

$Target = "${User}@${Host_}"
$RemoteTar = "/tmp/iris-deploy.tgz"
$Tarball = Join-Path $Root "scripts\deploy.tgz"

# GSSAPIAuthentication=no avoids ~60s delay per SSH on Windows
# Do NOT use ControlMaster on Windows OpenSSH 8.1 (hangs with getsockname failed)
$SshOpts = @(
    "-o", "BatchMode=yes",
    "-o", "ConnectTimeout=15",
    "-o", "ServerAliveInterval=30",
    "-o", "GSSAPIAuthentication=no",
    "-o", "PreferredAuthentications=publickey"
)
if ($SshKey) { $SshOpts = @("-i", $SshKey) + $SshOpts }

function Ssh-Remote([string]$RemoteCmd) {
    & ssh @SshOpts $Target $RemoteCmd 2>&1
}

function Scp-File([string]$Local, [string]$Remote) {
    $scpOpts = @(
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=15",
        "-o", "GSSAPIAuthentication=no",
        "-o", "PreferredAuthentications=publickey"
    )
    if ($SshKey) { $scpOpts = @("-i", $SshKey) + $scpOpts }
    & scp @scpOpts $Local "${Target}:${Remote}"
}

Write-Log "Log file: $LogFile" DarkGray
Write-Log "Target: $Target -> $RemotePath" White
Write-Log "Tip: each SSH step ~15-20s on LAN is normal; GSSAPI is disabled." DarkGray

Invoke-External "SSH test" { Ssh-Remote "echo ok" }

Invoke-External "mkdir remote" { Ssh-Remote "mkdir -p '$RemotePath'" }

if (Test-Path $Tarball) { Remove-Item $Tarball -Force }

Invoke-External "pack tarball" {
    Push-Location $Root
    try {
        $relTar = "scripts\deploy.tgz"
        if (Test-Path $relTar) { Remove-Item $relTar -Force }
        $tarLine = "tar -czf scripts\deploy.tgz --exclude=./web/node_modules --exclude=./web/.next --exclude=./.git --exclude=./scripts/deploy.tgz --exclude=./scripts/logs --exclude=./.venv --exclude=./venv --exclude=./.env --exclude=./.env.local --exclude=./deploy.env ."
        cmd /c $tarLine
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

$sizeKb = [math]::Round((Get-Item $Tarball).Length / 1kb, 1)
Write-Log "Local tarball: $sizeKb KB" White

Invoke-External "upload tarball to /tmp" { Scp-File $Tarball $RemoteTar }

Invoke-External "verify remote tarball" { Ssh-Remote "ls -la $RemoteTar" }

# 一次 SSH 完成解压 + 校验（带进度 echo，避免“假死”）
$remoteExtract = @"
set -e
echo '[remote] extract start'
tar xzf $RemoteTar -C '$($RemotePath)' --warning=no-unknown-keyword
echo '[remote] extract done'
rm -f $RemoteTar
echo '[remote] listing top files'
ls -la '$($RemotePath)' | head -25
test -f '$($RemotePath)/scripts/deploy.sh'
test -f '$($RemotePath)/docker-compose.yml'
echo '[remote] deploy.sh OK'
find '$($RemotePath)/scripts' -maxdepth 1 -name '*.sh' -exec sed -i 's/\r`$//' {} + 2>/dev/null || true
chmod +x '$($RemotePath)/scripts/'*.sh 2>/dev/null || true
echo '[remote] file count:' `$(find '$($RemotePath)' -type f | wc -l)
"@

Write-Log "Extracting on server (usually a few seconds for ~150KB)..." White
Invoke-External "extract and verify on server" { Ssh-Remote $remoteExtract } -Stream

$LocalEnv = Join-Path $Root ".env"
if (-not (Test-Path $LocalEnv)) {
    Write-Error "Missing .env. Copy .env.example to .env"
}
Invoke-External "upload .env" { Scp-File $LocalEnv "$RemotePath/.env" }

Remove-Item $Tarball -Force -ErrorAction SilentlyContinue

if ($SkipBuild) {
    Write-Log "SkipBuild: sync only, done." Yellow
    exit 0
}

$deployCmd = "export PATH=/usr/local/bin:/usr/bin:`$PATH && cd '$RemotePath' && bash scripts/deploy.sh"
Invoke-External "docker compose up (remote)" { Ssh-Remote $deployCmd } -Stream

Write-Log "Deploy succeeded." Green
Write-Log "  Web  http://${Host_}:3000"
Write-Log "  API  http://${Host_}:8000/docs"
