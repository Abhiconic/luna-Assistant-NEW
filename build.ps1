<# 
  Luna AI - Full Build Script
  Creates a SINGLE portable EXE that any user can just double-click.
  No installation required - no setup wizard, no registry entries.
  
  Usage: Right-click > Run with PowerShell
  Or:    .\build.ps1
  
  Steps:
    1. Build Python backend > dist/main/main.exe (PyInstaller)
    2. Build Electron frontend > app-dist/ (Vite) + dist-electron/ (TypeScript)
    3. Package everything > release/Luna AI.exe (single portable EXE)
#>

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   Luna AI - Portable EXE Builder"       -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# --- Step 1: Build Python backend with PyInstaller ---
Write-Host "[1/3] Building Python backend with PyInstaller..." -ForegroundColor Yellow
Write-Host ""

# Activate venv if it exists
$venvActivate = Join-Path $PSScriptRoot ".venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    Write-Host "  Activating .venv..." -ForegroundColor Gray
    & $venvActivate
} else {
    Write-Host "  WARNING: No .venv found - using global Python" -ForegroundColor DarkYellow
}

# Check pyinstaller is available
$pyinstaller = Get-Command pyinstaller -ErrorAction SilentlyContinue
if (-not $pyinstaller) {
    Write-Host "  Installing PyInstaller..." -ForegroundColor Gray
    pip install pyinstaller
}

# Stop any running instances of backend or python processes that might lock files
Write-Host "  Stopping potential background lock processes..." -ForegroundColor Gray
try {
    Stop-Process -Name "main" -Force -ErrorAction SilentlyContinue
    Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
    Stop-Process -Name "Luna AI" -Force -ErrorAction SilentlyContinue
    Stop-Process -Name "electron" -Force -ErrorAction SilentlyContinue
} catch {}

# Clean previous build with robust cmd rmdir fallback
if (Test-Path "dist\main") {
    Write-Host "  Cleaning previous dist/main..." -ForegroundColor Gray
    cmd.exe /c "rmdir /s /q `"dist\main`""
    if (Test-Path "dist\main") {
        # Fallback rename if still locked
        Rename-Item "dist\main" "dist\main_old_$([Guid]::NewGuid().ToString().Substring(0,8))" -ErrorAction SilentlyContinue
    }
}
if (Test-Path "build\main") {
    Write-Host "  Cleaning previous build/main..." -ForegroundColor Gray
    cmd.exe /c "rmdir /s /q `"build\main`""
    if (Test-Path "build\main") {
        # Fallback rename if still locked
        Rename-Item "build\main" "build\main_old_$([Guid]::NewGuid().ToString().Substring(0,8))" -ErrorAction SilentlyContinue
    }
}

# Run PyInstaller
Write-Host "  Running: python -m PyInstaller main.spec --noconfirm" -ForegroundColor Gray
python -m PyInstaller main.spec --noconfirm

if (-not (Test-Path "dist\main\main.exe")) {
    Write-Host ""
    Write-Host "  ERROR: PyInstaller failed - dist/main/main.exe not found!" -ForegroundColor Red
    Write-Host "  Check the build output above for errors." -ForegroundColor Red
    exit 1
}

$backendSize = [math]::Round((Get-Item "dist\main\main.exe").Length / 1MB, 1)
Write-Host "  SUCCESS: dist/main/main.exe ($backendSize MB)" -ForegroundColor Green
Write-Host ""

# --- Step 2: Build Electron frontend ---
Write-Host "[2/3] Building Electron frontend (Vite + TypeScript)..." -ForegroundColor Yellow
Write-Host ""

# Check node_modules
if (-not (Test-Path "node_modules")) {
    Write-Host "  Installing npm dependencies..." -ForegroundColor Gray
    npm install
}

# Build Vite (React) > app-dist/
Write-Host "  Building Vite frontend > app-dist/..." -ForegroundColor Gray
npx vite build

# Build Electron TypeScript > dist-electron/
Write-Host "  Compiling Electron TypeScript > dist-electron/..." -ForegroundColor Gray
npx tsc -p tsconfig.electron.json

if (-not (Test-Path "dist-electron\main.js")) {
    Write-Host "  ERROR: TypeScript compilation failed!" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path "app-dist\index.html")) {
    Write-Host "  ERROR: Vite build failed!" -ForegroundColor Red
    exit 1
}
Write-Host "  SUCCESS: Frontend built" -ForegroundColor Green
Write-Host ""

# --- Step 3: Package as Portable Folder & Zip ---
Write-Host "[3/3] Packaging unpacked directory and ZIP with electron-builder..." -ForegroundColor Yellow
Write-Host ""

# Clean previous release with robust cmd rmdir fallback
if (Test-Path "release") {
    Write-Host "  Cleaning previous release/..." -ForegroundColor Gray
    try {
        Remove-Item -Recurse -Force "release" -ErrorAction Stop
    } catch {
        try {
            cmd.exe /c "rmdir /s /q release"
        } catch {
            Write-Host "  [Warning] Could not fully clean release directory (possibly locked by Explorer or another process), proceeding anyway..." -ForegroundColor Yellow
        }
    }
}

Write-Host "  Running: npx electron-builder --win" -ForegroundColor Gray
npx electron-builder --win

# Rename win-unpacked to Luna Assistant for a cleaner distribution folder
if (Test-Path "release\win-unpacked") {
    if (Test-Path "release\Luna Assistant") {
        Write-Host "  Clearing old release/Luna Assistant folder..." -ForegroundColor Gray
        try {
            Stop-Process -Name "main" -Force -ErrorAction SilentlyContinue
            Stop-Process -Name "python" -Force -ErrorAction SilentlyContinue
            Stop-Process -Name "Luna AI" -Force -ErrorAction SilentlyContinue
            Stop-Process -Name "electron" -Force -ErrorAction SilentlyContinue
            Start-Sleep -Seconds 1
            Remove-Item -Recurse -Force "release\Luna Assistant" -ErrorAction Stop
        } catch {
            Write-Host "  [Warning] Folder locked. Will attempt fallback copy..." -ForegroundColor Yellow
        }
    }
    
    Write-Host "  Renaming release/win-unpacked to release/Luna Assistant..." -ForegroundColor Gray
    try {
        Rename-Item "release\win-unpacked" "Luna Assistant" -ErrorAction Stop
    } catch {
        Write-Host "  [Warning] Direct rename failed. Copying files recursively to Luna Assistant..." -ForegroundColor Yellow
        # Create destination directory if it doesn't exist
        if (!(Test-Path "release\Luna Assistant")) {
            New-Item -ItemType Directory -Force -Path "release\Luna Assistant" | Out-Null
        }
        # Copy contents recursively
        Copy-Item -Path "release\win-unpacked\*" -Destination "release\Luna Assistant" -Recurse -Force
        # Clean up win-unpacked
        Remove-Item -Recurse -Force "release\win-unpacked" -ErrorAction SilentlyContinue
    }
}

# Copy .env configuration file to release and AppData folders for production access
if (Test-Path ".env") {
    Write-Host "  Copying .env configuration file for production..." -ForegroundColor Gray
    Copy-Item -Path ".env" -Destination "release\Luna Assistant\.env" -Force
    Copy-Item -Path ".env" -Destination "release\Luna Assistant\resources\backend\.env" -Force
    $appDataFolder = "$env:APPDATA\luna-desktop"
    if (!(Test-Path $appDataFolder)) {
        New-Item -ItemType Directory -Force -Path $appDataFolder | Out-Null
    }
    Copy-Item -Path ".env" -Destination "$appDataFolder\.env" -Force
}

$unpackedExe = "release\Luna Assistant\Luna AI.exe"
if (Test-Path $unpackedExe) {
    # Find the zip artifact as well
    $zipFile = Get-ChildItem -Path "release" -Filter "*.zip" | Select-Object -First 1
    
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "   BUILD COMPLETE!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "  Unpacked Folder:  $(Resolve-Path "release\Luna Assistant")" -ForegroundColor Cyan
    Write-Host "  Executable:       $unpackedExe" -ForegroundColor Cyan
    if ($zipFile) {
        $zipSize = [math]::Round($zipFile.Length / 1MB, 1)
        Write-Host "  Shared ZIP file:  $($zipFile.FullName) ($zipSize MB)" -ForegroundColor Cyan
    }
    Write-Host ""
    Write-Host "  HOW TO DISTRIBUTE & USE:" -ForegroundColor White
    Write-Host "  ----------------------------------------" -ForegroundColor DarkGray
    Write-Host "  1. Share the entire 'Luna Assistant' folder (or the ZIP file)." -ForegroundColor White
    Write-Host "  2. Keep all files in the folder together (do NOT move the EXE out of the folder)." -ForegroundColor White
    Write-Host "  3. To run: Double-click 'Luna AI.exe' inside the 'Luna Assistant' folder." -ForegroundColor White
    Write-Host "  4. (Optional) Create a Desktop shortcut to 'Luna AI.exe' for quick access." -ForegroundColor White
    Write-Host ""
    Write-Host "  This folder runs directly on any PC without installation, setup, or lag!" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "  ERROR: Packaged executable not found at $unpackedExe!" -ForegroundColor Red
    Write-Host "  Check the electron-builder output above." -ForegroundColor Red
    exit 1
}
