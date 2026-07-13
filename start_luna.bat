@echo off
cd /d "%~dp0"

echo Cleaning up port locks and old instances...
:: Kill processes holding port 5000 (Flask Backend)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5000" ^| findstr "LISTENING"') do taskkill /f /pid %%a >nul 2>&1

:: Kill processes holding port 5173 (Vite Frontend)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING"') do taskkill /f /pid %%a >nul 2>&1

:: Kill old Electron instances
taskkill /f /im electron.exe >nul 2>&1

if not exist "dist-electron\main.js" (
    echo Compiling Electron modules...
    call npx tsc -p tsconfig.electron.json
)

echo Starting Luna Assistant...
npm run dev > luna_launch.log 2>&1
