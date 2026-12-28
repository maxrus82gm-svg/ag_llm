@echo off
setlocal
cd /d "%~dp0.."
set "PYTHONDONTWRITEBYTECODE=1"
set "TEMP=%CD%\_ultra_agent_test\W61D\run\w62gui\temp"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
if not defined W61D_TEST_REPORT_DIR set "W61D_TEST_REPORT_DIR=%CD%\reports\_local\SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001\run-%RANDOM%-%RANDOM%"
set "LEGACY=0"
if "%~1"=="--deferred-only" goto deferred
"%CD%\.venv\Scripts\python.exe" -B "%~dp0checks.py"
set "LEGACY=%errorlevel%"
if "%~1"=="--legacy-only" exit /b %LEGACY%
:deferred
"%CD%\.venv\Scripts\python.exe" -B "%~dp0review_checks.py"
if errorlevel 1 set "LEGACY=1"
"%CD%\.venv\Scripts\python.exe" -B "%~dp0deferred_checks.py"
if errorlevel 1 exit /b 1
if not "%LEGACY%"=="0" exit /b 1
exit /b 0
