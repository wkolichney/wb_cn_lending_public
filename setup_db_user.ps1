<#
  setup_db_user.ps1  -  ONE-TIME setup for build_db.ps1.

  What it does:
    1. Creates a limited MySQL user that can only touch one database.
    2. Saves that user's login with mysql_config_editor, so no password
       has to live in any script or on any command line.
    3. Tests the saved login.

  Usage (from the folder this file is in):
    .\setup_db_user.ps1
    .\setup_db_user.ps1 -Database wb_proj_doc -User wbloader

  You will be asked for:
    - a NEW password for the limited user (twice)
    - your MySQL root password (once, typed into mysql's own prompt)
    - the NEW password again (typed into mysql_config_editor's prompt)
  Safe to rerun: it resets the user's password and overwrites the saved login.
#>
param(
  [string]$Database  = "wb_proj_doc",  # the database build_db.ps1 creates tables in
  [string]$User      = "wbloader",
  [string]$LoginPath = "wbdb",           # name build_db.ps1 uses to look up the login
  [string]$Mysql     = "mysql"           # or full path to mysql.exe if it's not on PATH
)

$ErrorActionPreference = "Stop"

# ---------- find the MySQL tools ----------
$mysqlCmd = Get-Command $Mysql -ErrorAction SilentlyContinue
if (-not $mysqlCmd) { throw "Can't find '$Mysql'. Rerun with -Mysql 'C:\path\to\mysql.exe'." }
$Mysql  = $mysqlCmd.Source
$editor = Join-Path (Split-Path $Mysql) "mysql_config_editor.exe"
if (-not (Test-Path $editor)) { throw "Can't find mysql_config_editor.exe next to $Mysql." }

# Names go straight into SQL, so allow only plain characters
foreach ($n in $Database, $User) {
  if ($n -notmatch '^[A-Za-z0-9_]+$') { throw "Use only letters, digits and _ in names: '$n'" }
}

# ---------- choose the new user's password ----------
$s1 = Read-Host "New password for MySQL user '$User'" -AsSecureString
$s2 = Read-Host "Repeat it" -AsSecureString
$pw  = [Net.NetworkCredential]::new('', $s1).Password
$pw2 = [Net.NetworkCredential]::new('', $s2).Password
if ($pw -ne $pw2)    { throw "Passwords don't match." }
if ($pw.Length -lt 1) { throw "Use at least 1 character." }
if ($pw -match '#')   { Write-Host "Note: when mysql_config_editor asks, type the password exactly; '#' is fine there." -ForegroundColor Yellow }

# Escape for a MySQL string literal
$sqlPw = $pw.Replace('\', '\\').Replace("'", "''")

$sql = @"
CREATE USER IF NOT EXISTS '$User'@'localhost' IDENTIFIED BY '$sqlPw';
ALTER USER '$User'@'localhost' IDENTIFIED BY '$sqlPw';
GRANT ALL PRIVILEGES ON ``$Database``.* TO '$User'@'localhost';
FLUSH PRIVILEGES;
"@

# ---------- step 1: create the user as root ----------
# The SQL goes in through stdin, so the password never appears on a command line.
Write-Host "`n[1/3] Creating user '$User' with access to '$Database' only." -ForegroundColor Cyan
Write-Host "      Enter your MySQL ROOT password at the prompt:" -ForegroundColor Cyan
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$sql | & $Mysql -u root -p
$code = $LASTEXITCODE
$sql = $null; $sqlPw = $null; $pw = $null; $pw2 = $null
if ($code -ne 0) { throw "Creating the user failed (exit $code). Check the root password and try again." }
Write-Host "      Done." -ForegroundColor Green

# ---------- step 2: save the login ----------
Write-Host "`n[2/3] Saving the login as '$LoginPath'." -ForegroundColor Cyan
Write-Host "      Type the NEW '$User' password again at the prompt (answer y if asked to overwrite):" -ForegroundColor Cyan
& $editor set --login-path=$LoginPath --host=localhost --user=$User --password
if ($LASTEXITCODE -ne 0) { throw "mysql_config_editor failed (exit $LASTEXITCODE)." }

# ---------- step 3: test it ----------
Write-Host "`n[3/3] Testing the saved login..." -ForegroundColor Cyan
& $Mysql --login-path=$LoginPath -e "SELECT CURRENT_USER() AS logged_in_as;"
if ($LASTEXITCODE -ne 0) {
  throw "Login test failed. The password typed in step 2 probably didn't match. Rerun this script."
}

Write-Host "`nAll set. build_db.ps1 will now log in as '$User' via --login-path=$LoginPath." -ForegroundColor Green
Write-Host "Remember: your Python loaders need these credentials too (not root/root)." -ForegroundColor Yellow
