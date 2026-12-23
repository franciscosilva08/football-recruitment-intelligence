param([switch]$Rebuild, [switch]$Offline, [switch]$ConfigureOnly,
      [string]$Source = 'data/processed/wyscout-spain-2017-18',
      [string]$Output = 'data/processed/wyscout-spain-2017-18-dynamic')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
    $python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $python)) { $python = 'python' }
    if ($ConfigureOnly) {
        & $python scripts/generate_dynamic_powerbi.py --data $Output --configure-only
        if ($LASTEXITCODE -ne 0) { throw 'Power BI configuration failed' }
    } else {
        if ($Rebuild) { & (Join-Path $PSScriptRoot 'run.ps1') -Offline:$Offline }
        & $python -m football_recruitment.dynamic --source $Source --output $Output
        if ($LASTEXITCODE -ne 0) { throw 'Dynamic analytical generation failed' }
        & $python scripts/generate_dynamic_powerbi.py --data $Output
        if ($LASTEXITCODE -ne 0) { throw 'Power BI generation failed' }
    }
} finally {
    $env:PYTHONPATH = $previousPythonPath
    Pop-Location
}
