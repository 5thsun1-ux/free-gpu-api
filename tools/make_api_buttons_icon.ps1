# Create ~/Desktop/api-buttons.lnk -> pythonw.exe tools\api_buttons.py (GUI only, no console).
# Run from the repository root:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\make_api_buttons_icon.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pyw = Join-Path $root '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $pyw)) { $pyw = Join-Path $root '.venv\Scripts\python.exe' }
if (-not (Test-Path $pyw)) { throw "Python venv not found: $root\.venv (run: python -m venv .venv)" }

$WshShell = New-Object -ComObject WScript.Shell
$lnk = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\api-buttons.lnk")
$lnk.TargetPath = $pyw
$lnk.Arguments = "`"$root\tools\api_buttons.py`""
$lnk.WorkingDirectory = $root
$lnk.Description = "Free API button launcher (1 Gemini, 2 EXAONE, 3 Kaggle, 4 Colab, 5 DeepSeek, 6 Local)"
$lnk.Save()
Write-Host "Created: $env:USERPROFILE\Desktop\api-buttons.lnk"
