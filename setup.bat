@echo off
rem Double-click to set up (first time) and open the show + presenter view. "setup.bat reconfigure" to choose again.
cd /d "%~dp0"
if /i "%1"=="reconfigure" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "native\setup.ps1" -Reconfigure
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "native\setup.ps1"
)
if errorlevel 1 pause
