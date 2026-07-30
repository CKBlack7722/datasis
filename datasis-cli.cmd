@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-Datasis.ps1" -Mode Cli %*
exit /b %errorlevel%
