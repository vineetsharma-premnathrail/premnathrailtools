# Builds the Windows app (release) and its installer:
#   mobile\build\windows\installer\PremnathERP-Setup-<version>.exe
#
# Run from anywhere:  powershell -File mobile\windows\installer\build_installer.ps1
# Optional:           -Env env\prod.json   (default; settings file, see env\dev.example.json)
#                     -Makensis <path>     (NSIS makensis.exe; found automatically otherwise)
#
# The Windows version is in windows\installer\VERSION (separate from the
# Android version in pubspec.yaml). Bump it for every release, then upload
# the Setup .exe on the portal's Windows app page with exactly that version.

param(
    [string]$Env = "env\prod.json",
    [string]$Makensis = ""
)
$ErrorActionPreference = "Stop"
$mobile = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $mobile

$version = (Get-Content (Join-Path $PSScriptRoot "VERSION") -Raw).Trim()
if ($version -notmatch '^\d+\.\d+\.\d+$') { throw "windows\installer\VERSION must be like 2.0.0 (found '$version')." }
$p = $version.Split('.')
$buildNumber = [int]$p[0] * 10000 + [int]$p[1] * 100 + [int]$p[2]

if (-not (Test-Path $Env)) { throw "Settings file '$Env' not found. Copy env\dev.example.json and fill it in." }

if (-not $Makensis) {
    $candidates = @(
        "${env:ProgramFiles(x86)}\NSIS\makensis.exe",
        "$env:ProgramFiles\NSIS\makensis.exe"
    ) + (Get-ChildItem "$env:LOCALAPPDATA\electron-builder\Cache" -Recurse -Filter makensis.exe -ErrorAction SilentlyContinue |
         Where-Object { $_.Directory.Name -ne 'Bin' } | ForEach-Object FullName)
    $Makensis = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if (-not $Makensis) { throw "NSIS (makensis.exe) not found. Install NSIS (winget install NSIS.NSIS) or pass -Makensis." }

Write-Host "Building Premnath ERP for Windows $version ..."
flutter build windows --release --build-name $version --build-number $buildNumber --dart-define-from-file=$Env
if ($LASTEXITCODE -ne 0) { throw "flutter build windows failed." }

$release = Join-Path $mobile "build\windows\x64\runner\Release"
$outDir = Join-Path $mobile "build\windows\installer"
New-Item -ItemType Directory -Force $outDir | Out-Null
$out = Join-Path $outDir "PremnathERP-Setup-$version.exe"
$icon = Join-Path $mobile "windows\runner\resources\app_icon.ico"

& $Makensis /V2 "/DAPP_VERSION=$version" "/DSOURCE_DIR=$release" "/DAPP_ICON=$icon" "/DOUT_FILE=$out" (Join-Path $PSScriptRoot "premnath_erp.nsi")
if ($LASTEXITCODE -ne 0) { throw "makensis failed." }

$hash = (Get-FileHash $out -Algorithm SHA256).Hash
$size = [math]::Round((Get-Item $out).Length / 1MB, 1)
Write-Host ""
Write-Host "Installer: $out ($size MB)"
Write-Host "SHA-256:   $hash"
Write-Host "Upload it on the portal: profile menu > Windows app > Upload, version $version."
