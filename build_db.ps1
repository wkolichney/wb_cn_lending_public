<#
  build_db.ps1  -  create MySQL tables, then run the Python loaders.

  First time only: run .\setup_db_user.ps1 to create the database login.

  Usage (from anywhere):
    .\build_db.ps1                                   # create tables + run all loaders
    .\build_db.ps1 -Step create                      # only create tables
    .\build_db.ps1 -Step insert                      # only run loaders
    .\build_db.ps1 -Step insert -Only vdem,un_voting # rerun just some loaders
    .\build_db.ps1 -Step export                      # write the regression xlsx (not part of "all")
#>
param(
  [ValidateSet("all", "create", "insert", "export")]
  [string]$Step = "all",

  [string[]]$Only
)

# ---------------- config ----------------
$py        = "C:\Users\wkolichn\AppData\Local\Programs\Python\Python314\python.exe"
$mysql     = "mysql"   # or full path to mysql.exe if it's not on PATH
$loginPath = "wbdb"    # saved by setup_db_user.ps1; no password in this file

$createDir = "database\create_sql"
$exportDir = "database\export"
$insertDir = "database\insert_sql"

$createOrder = @(
  "country", "country_alternate", "project", "document", "sector",
  "china_fdi", "china_steel", "conflict", "dac_oda", "democracy",
  "dsa_credit", "trade_china", "un_voting", "vdem", "wb_indicator", "load_log"
)

$insertOrder = @(
  "country_project", "project_sector", "document_pull",
  "china_fdi", "china_steel", "conflict", "dac_oda", "dsa_credit",
  "trade_china", "un_voting", "vdem", "wb_indicator"
)
# ----------------------------------------

function Select-Names([string[]]$order) {
  if ($Only) { return $order | Where-Object { $Only -contains $_ } }
  return $order
}

function Invoke-Create {
  $names = @(Select-Names $createOrder)
  if ($names.Count -eq 0) { Write-Host "No create files selected, skipping." -ForegroundColor Yellow; return $true }

  Write-Host "`n##### CREATE TABLES #####" -ForegroundColor Magenta
  $lines = @("SET FOREIGN_KEY_CHECKS=0;")
  foreach ($n in $names) {
    $f = Join-Path $createDir "$n.sql"
    if (-not (Test-Path $f)) { Write-Host "Missing file: $f" -ForegroundColor Red; return $false }
    Write-Host "  $n"
    $lines += "source " + (Resolve-Path $f).Path.Replace('\', '/')
  }
  $lines += "SET FOREIGN_KEY_CHECKS=1;"

  # --login-path must be the first option
  & $mysql --login-path=$loginPath -e ($lines -join "`n") | Out-Host
  if ($LASTEXITCODE -ne 0) { Write-Host "MySQL create step failed (exit $LASTEXITCODE)." -ForegroundColor Red; return $false }
  Write-Host "Tables created." -ForegroundColor Green
  return $true
}

function Invoke-Insert {
  $names = @(Select-Names $insertOrder)
  if ($names.Count -eq 0) { Write-Host "No loaders selected, skipping." -ForegroundColor Yellow; return $true }

  Write-Host "`n##### RUN LOADERS #####" -ForegroundColor Magenta
  foreach ($name in $names) {
    $dir = Join-Path $insertDir $name
    if (-not (Test-Path (Join-Path $dir "main.py"))) { Write-Host "Missing: $dir\main.py" -ForegroundColor Red; return $false }

    Write-Host "`n=== $name ===" -ForegroundColor Cyan
    Push-Location $dir
    try {
      # Out-Host sends the prints to the screen instead of into the function's return value;
      # -u makes Python print each line right away instead of in chunks
      & $py -u main.py | Out-Host
      $code = $LASTEXITCODE
    } finally {
      Pop-Location
    }
    if ($code -ne 0) { Write-Host "$name failed (exit $code), stopping." -ForegroundColor Red; return $false }
  }
  Write-Host "`nAll loaders finished." -ForegroundColor Green
  return $true
}

function Invoke-Export {
  Write-Host "`n##### EXPORT #####" -ForegroundColor Magenta
  Push-Location $exportDir
  try {
    & $py -u main.py | Out-Host
    $code = $LASTEXITCODE
  } finally {
    Pop-Location
  }
  if ($code -ne 0) { Write-Host "export failed (exit $code)." -ForegroundColor Red; return $false }
  return $true
}

# Work relative to this script's folder, and put the terminal back where it was afterwards
Push-Location $PSScriptRoot
try {
  # Fail early with a clear message if tools are missing
  if ($Step -in "all", "insert", "export" -and -not (Test-Path $py)) {
    Write-Host "Python not found: $py" -ForegroundColor Red; exit 1
  }
  if ($Step -in "all", "create" -and -not (Get-Command $mysql -ErrorAction SilentlyContinue)) {
    Write-Host "mysql not found: $mysql" -ForegroundColor Red; exit 1
  }

  # Warn about -Only names that don't match anything
  if ($Only) {
    $known = $createOrder + $insertOrder
    $Only | Where-Object { $known -notcontains $_ } | ForEach-Object { Write-Host "Unknown name in -Only: $_" -ForegroundColor Yellow }
  }

  $ok = $true
  if ($Step -in "all", "create") { $ok = Invoke-Create }
  if ($ok -and $Step -in "all", "insert") { $ok = Invoke-Insert }
  if ($Step -eq "export") { $ok = Invoke-Export }

  if (-not $ok) { exit 1 }
} finally {
  Pop-Location
}