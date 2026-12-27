# Create ~/Desktop/installer.lnk -> pythonw.exe installer.py (GUI only, no console).
# Run from the folder containing installer.py:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\make_installer_icon.ps1
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$pyw = Join-Path $root '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $pyw)) { $pyw = Join-Path $root '.venv\Scripts\python.exe' }
if (-not (Test-Path $pyw)) { throw "Python venv not found: $root\.venv (run: python -m venv .venv)" }

$WshShell = New-Object -ComObject WScript.Shell
$lnk = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\installer.lnk")
$lnk.TargetPath = $pyw
$lnk.Arguments = "`"$root\installer.py`""
$lnk.WorkingDirectory = $root
$lnk.Description = "Installer: Free API + Local AI (LLM, image, video, TTS, music) - pick what to install"
$lnk.Save()
Write-Host "Created: $env:USERPROFILE\Desktop\installer.lnk"
