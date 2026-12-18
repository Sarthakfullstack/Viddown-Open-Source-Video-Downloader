# =======================================================
#  Viddown - One-Line Windows PowerShell Web Installer
#  Usage: irm https://raw.githubusercontent.com/Sarthakfullstack/Viddown-Open-Source-Video-Downloader/main/install.ps1 | iex
# =======================================================

$ErrorActionPreference = "Stop"

$AppName       = "Viddown"
$AppTitle      = "Viddown - Universal Media Downloader"
$RepoOwner     = "Sarthakfullstack"
$RepoName      = "Viddown-Open-Source-Video-Downloader"
$InstallDir    = "$env:LOCALAPPDATA\Programs\$AppName"
$ExePath       = "$InstallDir\$AppName.exe"
$IconPath      = "$InstallDir\icon.ico"
$RawRepoBase   = "https://raw.githubusercontent.com/$RepoOwner/$RepoName/main"

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Red
Write-Host "   Installing $AppTitle...                                " -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Red
Write-Host ""

# 1. Create install directory
if (!(Test-Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}

# 2. Download icon for shortcuts
try {
    Invoke-WebRequest -Uri "$RawRepoBase/icon.ico" -OutFile $IconPath -UseBasicParsing -ErrorAction SilentlyContinue
} catch {
    # Non-critical if icon download fails
}

# 3. Find latest release executable from GitHub API
Write-Host "[1/4] Fetching latest release from GitHub..." -ForegroundColor Cyan
$ApiUrl = "https://api.github.com/repos/$RepoOwner/$RepoName/releases/latest"
$DownloadUrl = ""

try {
    $Release = Invoke-RestMethod -Uri $ApiUrl -UseBasicParsing -Headers @{ "User-Agent" = "Viddown-Installer" }
    $Asset = $Release.assets | Where-Object { $_.name -like "*.exe" } | Select-Object -First 1
    if ($Asset) {
        $DownloadUrl = $Asset.browser_download_url
        Write-Host "      Found release asset: $($Asset.name) ($([math]::Round($Asset.size / 1MB, 1)) MB)" -ForegroundColor Gray
    }
} catch {
    Write-Host "      (Checking fallback release channel...)" -ForegroundColor Gray
}

if ([string]::IsNullOrWhiteSpace($DownloadUrl)) {
    # Fallback to standard release asset URL
    $DownloadUrl = "https://github.com/$RepoOwner/$RepoName/releases/download/v1.0.0/$AppName.exe"
}

# 4. Download the executable
Write-Host "[2/4] Downloading $AppName.exe..." -ForegroundColor Cyan
try {
    # Using WebClient with progress indication
    $WebClient = New-Object System.Net.WebClient
    $WebClient.Headers.Add("User-Agent", "Viddown-Installer")
    $WebClient.DownloadFile($DownloadUrl, $ExePath)
} catch {
    # Fallback to Invoke-WebRequest
    Invoke-WebRequest -Uri $DownloadUrl -OutFile $ExePath -UseBasicParsing
}

if (!(Test-Path $ExePath) -or ((Get-Item $ExePath).Length -lt 1000000)) {
    Write-Host ""
    Write-Host "[!] Could not download $AppName.exe directly from releases." -ForegroundColor Yellow
    Write-Host "    Please ensure you have drafted and published a release at:" -ForegroundColor Yellow
    Write-Host "    https://github.com/$RepoOwner/$RepoName/releases" -ForegroundColor White
    Write-Host ""
    exit 1
}

# 5. Create Desktop and Start Menu Shortcuts
Write-Host "[3/4] Creating Desktop & Start Menu shortcuts..." -ForegroundColor Cyan
$WScriptShell = New-Object -ComObject WScript.Shell

# Desktop shortcut
$DesktopShortcut = $WScriptShell.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\$AppName.lnk")
$DesktopShortcut.TargetPath = $ExePath
$DesktopShortcut.WorkingDirectory = $InstallDir
if (Test-Path $IconPath) { $DesktopShortcut.IconLocation = $IconPath }
$DesktopShortcut.Description = $AppTitle
$DesktopShortcut.Save()

# Start Menu shortcut
$StartMenuDir = "$([Environment]::GetFolderPath('Programs'))\$AppName"
if (!(Test-Path $StartMenuDir)) {
    New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
}
$StartShortcut = $WScriptShell.CreateShortcut("$StartMenuDir\$AppName.lnk")
$StartShortcut.TargetPath = $ExePath
$StartShortcut.WorkingDirectory = $InstallDir
if (Test-Path $IconPath) { $StartShortcut.IconLocation = $IconPath }
$StartShortcut.Description = $AppTitle
$StartShortcut.Save()

# 6. Complete and Launch
Write-Host "[4/4] Installation Complete!" -ForegroundColor Green
Write-Host ""
Write-Host "==========================================================" -ForegroundColor Red
Write-Host "   $AppName is now installed and ready to use!           " -ForegroundColor White
Write-Host "   Desktop and Start Menu shortcuts have been created.   " -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Red
Write-Host ""

Start-Process -FilePath $ExePath
