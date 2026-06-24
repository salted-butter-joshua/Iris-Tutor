#Requires -Version 5.1
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$OutDir = Join-Path $Root "docker\vendor"
$Out = Join-Path $OutDir "en_core_web_sm-3.8.0-py3-none-any.whl"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

if ((Test-Path $Out) -and ((Get-Item $Out).Length -gt 1MB)) {
    Write-Host "spacy wheel already present: $Out"
    exit 0
}

$urls = @(
    "https://ghfast.top/https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
    "https://mirror.ghproxy.com/https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
    "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
)

foreach ($url in $urls) {
    Write-Host "Trying $url ..."
    try {
        Invoke-WebRequest -Uri $url -OutFile $Out -TimeoutSec 300
        if ((Get-Item $Out).Length -gt 1MB) {
            Write-Host "Saved $Out ($((Get-Item $Out).Length) bytes)"
            exit 0
        }
    } catch {
        Write-Host "Failed: $_"
    }
    if (Test-Path $Out) { Remove-Item -Force $Out }
}

Write-Error "Could not download en_core_web_sm wheel. Copy manually to docker\vendor\"
exit 1
