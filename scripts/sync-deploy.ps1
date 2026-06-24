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

function Merge-DeployHostIntoDotEnv {
    param([string]$DeployHost, [string]$EnvPath)
    $lines = @()
    if (Test-Path $EnvPath) {
        $raw = [System.IO.File]::ReadAllText($EnvPath)
        $raw = $raw.TrimStart([char]0xFEFF)
        $lines = $raw -split "`r?`n"
    }
    $map = [ordered]@{}
    foreach ($line in $lines) {
        if ($line -match '^\s*#' -or $line -match '^\s*$') { continue }
        $kv = $line -split '=', 2
        if ($kv.Count -eq 2) {
            $key = $kv[0].Trim().TrimStart([char]0xFEFF)
            $map[$key] = $kv[1].Trim().TrimEnd("`r")
        }
    }
    $map['DEPLOY_HOST'] = $DeployHost
    if (-not $map.Contains('MINIMAX_API_KEY')) {
        $map['MINIMAX_API_KEY'] = ''
    }
    $out = [System.Collections.Generic.List[string]]::new()
    if (-not (Test-Path $EnvPath)) {
        $out.Add("# auto from deploy.env - set MINIMAX_API_KEY")
    }
    foreach ($k in $map.Keys) {
        $out.Add("${k}=$($map[$k])")
    }
    $dir = Split-Path -Parent $EnvPath
    if ($dir -and -not (Test-Path $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding $false
    $text = ($out -join "`n") + "`n"
    [System.IO.File]::WriteAllText($EnvPath, $text, $utf8NoBom)
    Write-Log "Merged DEPLOY_HOST=$DeployHost into .env (UTF-8 no BOM, LF)" DarkGray
}

function New-DeployTarball {
    param(
        [string]$ProjectRoot,
        [string]$OutputPath
    )
    $excludes = @(
        "./web/node_modules",
        "./web/.next",
        "./.git",
        "./.venv",
        "./venv",
        "./.env",
        "./.env.local",
        "./deploy.env",
        "./scripts/logs",
        "./scripts/deploy.tgz",
        "./tutor.db",
        "./tutor.db-wal",
        "./tutor.db-shm",
        "./.cursor"
    )
    # NOTE: comments kept ASCII-only here. The file lacks UTF-8 BOM so PS 5.1
    # reads CJK as system codepage; some byte sequences look like unmatched
    # quotes and break subsequent parsing.
    # Output is a relative path to avoid GNU tar treating C:/E: as a remote.
    # Call via cmd.exe /c: PS & with array splat drops -czf on the way to
    # MSYS tar; cmd single-string is reliable.
    # --warning=no-file-changed: local dev server/IDE touching .git etc gives
    # GNU tar exit 1; tarball is still fine. We treat code>=2 as real failure.
    $excludeStr = ($excludes | ForEach-Object { "--exclude $_" }) -join " "
    $tarCmd = "tar --warning=no-file-changed -czf .iris-deploy.tmp.tgz $excludeStr ."

    Push-Location $ProjectRoot
    try {
        if (Test-Path ".iris-deploy.tmp.tgz") {
            Remove-Item ".iris-deploy.tmp.tgz" -Force -ErrorAction SilentlyContinue
        }
        $stderr = & cmd.exe /c "$tarCmd 2>&1"
        $code = $LASTEXITCODE
        if ($stderr) {
            $text = ($stderr | Out-String).Trim()
            if ($text) { Write-Log "tar: $text" DarkGray }
        }
        if ($code -ge 2) {
            throw "tar pack failed (exit $code). Close local API/DB if files are locked."
        }
        if (-not (Test-Path ".iris-deploy.tmp.tgz")) {
            throw "tar did not create temp output: .iris-deploy.tmp.tgz"
        }
        $tarSize = (Get-Item ".iris-deploy.tmp.tgz").Length
        if ($tarSize -lt 1024) {
            throw "tar output suspiciously small ($tarSize bytes), check excludes"
        }
        Move-Item -Force ".iris-deploy.tmp.tgz" $OutputPath
        # tar may exit 1 as warning (e.g. file changed during read); tarball
        # is fine. Clear LASTEXITCODE so Invoke-External does not see failure.
        $global:LASTEXITCODE = 0
    } finally {
        Pop-Location
    }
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
$Tarball = Join-Path $env:TEMP ("iris-deploy-{0}.tgz" -f (Get-Date -Format "yyyyMMddHHmmss"))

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
    Write-Host "    (SSH connecting, usually 10-20s on Windows LAN...)" -ForegroundColor DarkGray
    & ssh @SshOpts $Target $RemoteCmd 2>&1
}

function Scp-File([string]$Local, [string]$Remote) {
    Write-Host "    (SCP uploading...)" -ForegroundColor DarkGray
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
Write-Log "Tip: Windows OpenSSH opens a new connection per step (~15s each). Steps are batched where possible." DarkGray

# One SSH round-trip: connectivity check + ensure remote dir
Invoke-External "SSH prep (connect + mkdir)" { Ssh-Remote "mkdir -p '$RemotePath' && echo ok" }

if (Test-Path $Tarball) { Remove-Item $Tarball -Force -ErrorAction SilentlyContinue }

$spacyWheel = Join-Path $Root "docker\vendor\en_core_web_sm-3.8.0-py3-none-any.whl"
if (-not (Test-Path $spacyWheel) -or (Get-Item $spacyWheel).Length -lt 1MB) {
    Write-Log "Kokoro build needs vendored spacy wheel; fetching..." Yellow
    & (Join-Path $Root "scripts\fetch-spacy-wheel.ps1")
}

Invoke-External "pack tarball" {
    New-DeployTarball -ProjectRoot $Root -OutputPath $Tarball
}

$sizeKb = [math]::Round((Get-Item $Tarball).Length / 1kb, 1)
Write-Log "Local tarball: $sizeKb KB" White

Invoke-External "upload tarball to /tmp" { Scp-File $Tarball $RemoteTar }

# extract step also verifies deploy.sh / docker-compose.yml (skip separate ls SSH)
$remoteExtract = @(
    "set -e"
    "test -f '$RemoteTar' || { echo 'missing tarball'; exit 1; }"
    "echo '[remote] tarball:' `$(ls -lh '$RemoteTar' | awk '{print `$5}')"
    "tar xzf $RemoteTar -C '$RemotePath' --warning=no-unknown-keyword"
    "echo '[remote] extract done'"
    "rm -f $RemoteTar"
    "echo '[remote] listing top files'"
    "ls -la '$RemotePath' | head -25"
    "test -f '$RemotePath/scripts/deploy.sh'"
    "test -f '$RemotePath/docker-compose.yml'"
    "echo '[remote] deploy.sh OK'"
    "find '$RemotePath/scripts' -maxdepth 1 -name '*.sh' -exec sed -i 's/\r`$//' {} + 2>/dev/null || true"
    "chmod +x '$RemotePath/scripts/'*.sh 2>/dev/null || true"
    "echo '[remote] file count:' `$(find '$RemotePath' -type f | wc -l)"
) -join "`n"

Write-Log "Extracting on server (usually a few seconds for ~150KB)..." White
Invoke-External "extract and verify on server" { Ssh-Remote $remoteExtract } -Stream

$LocalEnv = Join-Path $Root ".env"
if (-not (Test-Path $LocalEnv)) {
    Write-Log "No .env — creating from .env.example + deploy.env" Yellow
    $example = Join-Path $Root ".env.example"
    if (Test-Path $example) {
        Copy-Item $example $LocalEnv
    } else {
        "MINIMAX_API_KEY=" | Set-Content -Path $LocalEnv -Encoding UTF8
    }
}
Merge-DeployHostIntoDotEnv -DeployHost $Host_ -EnvPath $LocalEnv
Invoke-External "upload .env" { Scp-File $LocalEnv "$RemotePath/.env" }

Remove-Item $Tarball -Force -ErrorAction SilentlyContinue

if ($SkipBuild) {
    Write-Log "SkipBuild: sync only, done." Yellow
    exit 0
}

$deployCmd = "export PATH=/usr/local/bin:/usr/bin:`$PATH && cd '$RemotePath' && sed -i 's/\r`$//' .env 2>/dev/null; sed -i '1s/^\xEF\xBB\xBF//' .env 2>/dev/null; bash scripts/deploy.sh"
Invoke-External "docker compose up (remote)" { Ssh-Remote $deployCmd } -Stream

Write-Log "Deploy succeeded." Green
Write-Log "  Web  https://${Host_}  (HTTP :3000 备用)"
Write-Log "  API  https://${Host_}/api/docs"
