param([switch]$Offline, [switch]$SetupOnly, [switch]$Test, [switch]$Import,
      [string]$Competition = 'all')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
    $python = Join-Path $PSScriptRoot '.venv-v12/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath 'data/processed/wyscout-spain-2017-18/analysis_manifest.json')) {
        & (Join-Path $PSScriptRoot 'run.ps1') -Offline:$Offline
    }
    & (Join-Path $PSScriptRoot 'run_v12.ps1') -Offline:$Offline -SetupOnly
    if ($Import -or -not (Test-Path -LiteralPath 'data/processed/v1.3/catalog_manifest.json')) {
        $arguments = @('--competition', $Competition)
        if ($Offline) { $arguments += '--offline' }
        & $python -m football_recruitment.multileague @arguments
        if ($LASTEXITCODE -ne 0) { throw 'Domestic ingestion failed.' }
    }
    & $python -c "from football_recruitment.multileague import DEFAULT_CATALOG, validate_catalog; print('Competition-seasons:', ', '.join(validate_catalog(DEFAULT_CATALOG)['scopes']))"
    if ($LASTEXITCODE -ne 0) { throw 'Domestic catalog verification failed.' }
    if ($Test) {
        & $python -m pytest -q
        if ($LASTEXITCODE -ne 0) { throw 'Automated tests failed.' }
    }
    if (-not $SetupOnly) {
        Write-Host 'Open http://127.0.0.1:8000. Press Ctrl+C to stop the service.'
        & $python -m football_recruitment.assistant.api
        if ($LASTEXITCODE -ne 0) { throw 'Local application stopped with an error.' }
    }
} finally {
    $env:PYTHONPATH = $previousPythonPath
    Pop-Location
}
