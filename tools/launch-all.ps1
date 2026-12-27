# Launch all six sources in priority order: Gemini -> EXAONE -> Kaggle -> Colab -> DeepSeek -> Local
# Desktop icon (launch-all.lnk) points here. Progress: console + logs\launch-all-<timestamp>.log
$ErrorActionPreference = 'Continue'
Set-Location -Path $PSScriptRoot
& ".\.venv\Scripts\python.exe" ".\launch_all.py" @args
Write-Host ""
Write-Host "Done. Press any key to close..."
Read-Host
