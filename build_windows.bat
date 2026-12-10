@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STAGE=entering the project folder"
cd /d "%~dp0"
if errorlevel 1 goto failed
set "PYTHON=.venv\Scripts\python.exe"
set "STAGE=checking the project interpreter"
if not exist "%PYTHON%" (
    echo Run setup_windows.bat first.
    goto failed
)
"%PYTHON%" -E -c "import sys; sys.exit(sys.version_info[:3] == (3,10,0) or sys.prefix == sys.base_prefix)"
if errorlevel 1 (
    echo Check .venv. PyInstaller requires a Python patch release newer than 3.10.0.
    goto failed
)
set "STAGE=checking the build inputs"
if not exist "assets\aquaria.ico" (
    echo The source package is missing assets\aquaria.ico.
    goto failed
)
if exist "dist\Aquaria" (
    echo Move the existing dist\Aquaria build aside before building again.
    goto failed
)
set "STAGE=installing test and build dependencies"
"%PYTHON%" -E -m pip --disable-pip-version-check install -r requirements-dev.txt
if errorlevel 1 goto failed
set "STAGE=running tests"
set "QT_QPA_PLATFORM=offscreen"
"%PYTHON%" -E -m pytest -q
if errorlevel 1 goto failed
set "QT_QPA_PLATFORM="
set "STAGE=running PyInstaller"
"%PYTHON%" -E -m PyInstaller --windowed --onedir --name Aquaria --icon "assets\aquaria.ico" "main.py"
if errorlevel 1 goto failed
set "STAGE=copying the bundled documentation"
for %%F in (README.md PRIVACY.md THIRD_PARTY.md) do (
    copy /y "%%F" "dist\Aquaria\%%F" >nul
    if errorlevel 1 goto failed
)
echo Build complete. Distribute the whole dist\Aquaria folder including _internal.
echo Follow RELEASE_CHECKLIST.md before publishing the build.
if not defined AQUARIA_NONINTERACTIVE pause
exit /b 0

:failed
echo Build failed while %STAGE%. Review the output above.
if not defined AQUARIA_NONINTERACTIVE pause
exit /b 1
