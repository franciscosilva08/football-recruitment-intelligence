param([switch]$Offline, [switch]$SetupOnly, [switch]$Test)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $PSScriptRoot 'src'
    $python = Join-Path $PSScriptRoot '.venv-v12/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        if ($Offline) { throw 'Create the V1.2 environment using run_v12.ps1 before offline execution.' }
        if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -m venv .venv-v12 }
        else { & python -m venv .venv-v12 }
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 virtual environment creation failed.' }
    }
    if (-not $Offline) {
        & $python -m pip install -r requirements-v1.2.txt
        if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
        Push-Location (Join-Path $PSScriptRoot 'web')
        try {
            & npm.cmd ci
            if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
            & npm.cmd run build
            if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
        } finally { Pop-Location }
    }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Python dependency validation failed.' }
    if (-not (Test-Path -LiteralPath 'web/dist/index.html')) { throw 'Run the online setup to build the frontend before offline use.' }
    if (-not (Test-Path -LiteralPath 'data/processed/wyscout-spain-2017-18-dynamic/dynamic_manifest.json')) {
        & $python -m football_recruitment.dynamic
        if ($LASTEXITCODE -ne 0) { throw 'Dynamic analytical generation failed. Restore the verified baseline exports.' }
    }
    & $python -c "from football_recruitment.assistant.engine import RecruitmentEngine; from football_recruitment.dynamic import verify, DEFAULT_OUTPUT; e=RecruitmentEngine(); verify(DEFAULT_OUTPUT, 'dynamic_manifest.json'); print('Verified historical snapshot:', e.dataset()['run_id'])"
    if ($LASTEXITCODE -ne 0) { throw 'Analytical snapshot verification failed. Follow the V1.1 data setup instructions.' }
    if ($Test) {
        & $python -m pytest -q
        if ($LASTEXITCODE -ne 0) { throw 'Automated tests failed.' }
    }
    if (-not $SetupOnly) {
        Write-Host 'Open http://127.0.0.1:8000 in your browser. Press Ctrl+C to stop the local service.'
        & $python -m football_recruitment.assistant.api
        if ($LASTEXITCODE -ne 0) { throw 'Local application stopped with an error.' }
    }
} finally {
    $env:PYTHONPATH = $previousPythonPath
    Pop-Location
}
