# LAAW CLI entry point (Windows PowerShell).
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = Join-Path $root "cli"

$python = Get-Command python, python3 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($null -eq $python) {
    Write-Error "No Python interpreter found (looked for 'python' and 'python3')."
    exit 1
}

& $python.Source -m laaw @args
