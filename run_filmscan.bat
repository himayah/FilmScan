@echo off
setlocal
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
    echo [FilmScan] "uv" was not found.
    echo Please install uv first, then run this file again.
    echo https://docs.astral.sh/uv/getting-started/installation/
    echo.
    pause
    exit /b 1
)

echo [FilmScan] Syncing dependencies...
uv sync
if errorlevel 1 (
    echo [FilmScan] Failed to sync dependencies. Check your internet connection.
    echo.
    pause
    exit /b 1
)

echo [FilmScan] Starting...
powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath 'uv' -ArgumentList 'run','filmscan' -WindowStyle Hidden -WorkingDirectory '%~dp0'"

endlocal
