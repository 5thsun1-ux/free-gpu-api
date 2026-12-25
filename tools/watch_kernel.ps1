param(
  [Parameter(Mandatory = $true)][string]$Kernel,
  [Parameter(Mandatory = $true)][string]$OutDir,
  [int]$MaxMinutes = 60
)

# Watches a Kaggle server kernel:
#   1. polls `kaggle kernels status` and records status changes in <OutDir>\status.txt
#   2. once RUNNING, follows `kaggle kernels logs -f` into <OutDir>\follow.txt
#   3. exits when the BENCH line or an error appears, or when MaxMinutes elapses
# `kaggle kernels logs -f` never ends while the server keeps sending heartbeats,
# and the log stream API returns 400 while the kernel is still QUEUED.

$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUNBUFFERED = '1'

$repoRoot = Split-Path -Parent $PSScriptRoot
$kaggle = Join-Path $repoRoot '.venv\Scripts\kaggle.exe'
if (-not (Test-Path $kaggle)) { $kaggle = 'kaggle' }

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$stat = Join-Path $OutDir 'status.txt'
$follow = Join-Path $OutDir 'follow.txt'
$err = Join-Path $OutDir 'follow.err'
Remove-Item $stat, $follow, $err -Force -ErrorAction SilentlyContinue

$last = ''
$p = $null
$deadline = (Get-Date).AddMinutes($MaxMinutes)
while ((Get-Date) -lt $deadline) {
  $s = (& $kaggle kernels status $Kernel 2>&1 | Out-String).Trim()
  if ($s -ne $last) {
    "$(Get-Date -Format 'HH:mm:ss') $s" | Add-Content -Encoding UTF8 $stat
    $last = $s
  }
  if ($s -match 'RUNNING') {
    if (-not $p -or $p.HasExited) {
      $p = Start-Process -FilePath $kaggle -ArgumentList 'kernels', 'logs', $Kernel, '-f' `
        -RedirectStandardOutput $follow -RedirectStandardError $err -PassThru -NoNewWindow
    }
    if (Test-Path $follow) {
      $hit = Select-String -Path $follow -Pattern 'BENCH |BENCH failed|Traceback|RuntimeError|never answered|exited' -ErrorAction SilentlyContinue | Select-Object -First 1
      if ($hit) { break }
    }
  }
  if ($s -match 'ERROR|COMPLETE|CANCEL') { break }
  Start-Sleep -Seconds 15
}

if ($p -and !$p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }

'--- status ---'
Get-Content $stat -ErrorAction SilentlyContinue
'--- log hits ---'
Select-String -Path $follow -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|Strata is serving|Traceback|Error|error' -ErrorAction SilentlyContinue |
  ForEach-Object { $_.Line } | Select-Object -Last 15
'--- tail ---'
Get-Content $follow -Tail 8 -ErrorAction SilentlyContinue
