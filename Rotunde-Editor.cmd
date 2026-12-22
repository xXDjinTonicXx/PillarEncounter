@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Scripts\Build-Rotunde.ps1" %*
set "Result=%ERRORLEVEL%"
if not "%Result%"=="0" if "%~1"=="" pause
exit /b %Result%
