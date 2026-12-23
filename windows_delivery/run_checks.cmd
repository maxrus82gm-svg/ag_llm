@echo off
setlocal
cd /d "%~dp0.."
set "PYTHONDONTWRITEBYTECODE=1"
set "TEMP=%CD%\_ultra_agent_test\W61AB\run\temp"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
"%CD%\.venv\Scripts\python.exe" -B "%~dp0checks.py"
exit /b %errorlevel%
