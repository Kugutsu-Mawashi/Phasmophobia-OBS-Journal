@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 journal_bridge.py 
) else (
  python journal_bridge.py 
)
pause
