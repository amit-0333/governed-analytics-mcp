# -- one-time setup on Windows
param([string]$OldFolder = "")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function check($step) {
    if ($LASTEXITCODE -ne 0) { throw "failed at: $step" }
}

if ($OldFolder -ne "") {
    Copy-Item "$OldFolder\data\*.csv" data\
    foreach ($name in "llm.env", ".env") {
        if (Test-Path "$OldFolder\$name") { Copy-Item "$OldFolder\$name" . }
    }
}

if (-not (Test-Path venv)) { python -m venv venv; check "create venv" }
.\venv\Scripts\python.exe -m pip install -q -r requirements.txt; check "install packages"
.\venv\Scripts\python.exe -m scripts.load_data; check "load data"
.\venv\Scripts\python.exe -m scripts.data_quality; check "data quality"
.\venv\Scripts\python.exe -m pytest -q; check "tests"
.\venv\Scripts\python.exe -m evaluation.make_answer_key; check "answer key"
Write-Host "Setup finished. Next: open docs\SETUP.md and continue from step 2."
