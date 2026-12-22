@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scripts\Start-LAN.ps1" %*
set "Result=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %Result%
