<#
.SYNOPSIS
  Northymorse setup helper for Windows (interactive).
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Get-Python {
    $candidates = @(
        @{ Exe = "py";     Args = @("-3.11") },
        @{ Exe = "python"; Args = @() }
    )
    foreach ($c in $candidates) {
        if (-not (Get-Command $c.Exe -ErrorAction SilentlyContinue)) { continue }
        & $c.Exe @($c.Args) -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,11) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) { return $c }
    }
    return $null
}

function Ensure-Venv {
    $py = Get-Python
    if (-not $py) {
        Write-Host "Python 3.11 is required (mediapipe 0.10.18). Install it from python.org and run again." -ForegroundColor Red
        exit 1
    }
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        Write-Host "Creating virtual environment in .venv ..."
        & $py.Exe @($py.Args) -m venv .venv
    }
    & ".venv\Scripts\python.exe" -m pip install --upgrade pip | Out-Null
}

function Setup-Dev {
    Ensure-Venv
    & ".venv\Scripts\python.exe" -m pip install -e ".[dev]"
    Write-Host "Running tests ..."
    & ".venv\Scripts\python.exe" -m pytest -q
    Write-Host ""
    Write-Host "Done. Run the app with:  .venv\Scripts\python.exe -m northymorse" -ForegroundColor Green
}

function Build-App {
    Ensure-Venv
    & ".venv\Scripts\python.exe" -m pip install -e ".[build]"
    & ".venv\Scripts\python.exe" -m PyInstaller "packaging\northymorse.spec" --noconfirm --clean

    $iscc = @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if ($iscc) {
        & $iscc "installer\northymorse.iss"
        Write-Host "Installer: dist\Northymorse-Setup-0.1.0.exe" -ForegroundColor Green
    } else {
        Write-Host "Inno Setup 6 was not found. Install it from jrsoftware.org and run again."
        Write-Host "The portable build is in dist\Northymorse."
    }
}

Write-Host "Northymorse setup"
Write-Host "  [1] Development environment (venv, editable install, tests)"
Write-Host "  [2] Build installable app (PyInstaller + installer)"
Write-Host "  [q] Quit"
$choice = Read-Host "Choose"

switch ($choice) {
    "1" { Setup-Dev }
    "2" { Build-App }
    default { Write-Host "Bye." }
}
