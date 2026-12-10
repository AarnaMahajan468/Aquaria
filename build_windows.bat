@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 goto failed
set QT_QPA_PLATFORM=offscreen
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto failed
set QT_QPA_PLATFORM=
".venv\Scripts\python.exe" make_icon.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onedir --name Aquaria --icon assets\aquaria.ico main.py
if errorlevel 1 goto failed
copy /y README.md dist\Aquaria\README.md >nul
copy /y PRIVACY.md dist\Aquaria\PRIVACY.md >nul
copy /y THIRD_PARTY.md dist\Aquaria\THIRD_PARTY.md >nul
echo.
echo Build complete: dist\Aquaria\Aquaria.exe
echo Share the entire dist\Aquaria folder, including _internal.
echo Test on another Windows computer before publishing. See RELEASE_CHECKLIST.md.
pause
exit /b 0
:missing
echo Run setup_windows.bat first.
pause
exit /b 1
:failed
echo.
echo Build stopped after an error. Read the output above.
pause
exit /b 1
