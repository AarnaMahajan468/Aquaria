@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" goto missing
start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py"
exit /b 0
:missing
echo Please run setup_windows.bat first.
pause
exit /b 1
