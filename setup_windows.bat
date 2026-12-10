@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 (
    echo Could not enter the project folder.
    goto failed
)
set "SETUP_LOG=setup.log"
> "%SETUP_LOG%" echo Aquaria setup diagnostics
if errorlevel 1 (
    echo Could not write setup.log in the project folder.
    goto failed
)
set "VENV_PYTHON=.venv\Scripts\python.exe"
set "SUPPORTED=import struct,sys,sysconfig; sys.exit(not (sys.implementation.name == 'cpython' and (3,10) <= sys.version_info[:2] < (3,16) and struct.calcsize('P') == 8 and sysconfig.get_platform() in ('win-amd64','win-arm64')))"
if exist "%VENV_PYTHON%" goto validate_venv
if exist ".venv" goto incomplete_venv

echo Looking for Windows x64 or ARM64 CPython...
if not "%~1"=="" goto explicit_python
if defined CONDA_PREFIX if exist "%CONDA_PREFIX%\python.exe" goto conda_python
goto launcher_python

:explicit_python
set "BASE_PYTHON=%~1"
"%BASE_PYTHON%" -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto python_failed
goto create_explicit

:conda_python
set "BASE_PYTHON=%CONDA_PREFIX%\python.exe"
"%BASE_PYTHON%" -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if not errorlevel 1 goto create_explicit

:launcher_python
py -3.12 -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if not errorlevel 1 goto create_312
py -3 -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if not errorlevel 1 goto create_latest
python.exe -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto python_failed
set "BASE_PYTHON=python.exe"

:create_explicit
echo Creating .venv...
"%BASE_PYTHON%" -E -m venv --without-pip .venv >> "%SETUP_LOG%" 2>&1
goto created

:create_312
echo Creating .venv with Python 3.12...
py -3.12 -E -m venv --without-pip .venv >> "%SETUP_LOG%" 2>&1
goto created

:create_latest
echo Creating .venv...
py -3 -E -m venv --without-pip .venv >> "%SETUP_LOG%" 2>&1

:created
if errorlevel 1 goto venv_failed
if not exist "%VENV_PYTHON%" goto incomplete_venv

:validate_venv
"%VENV_PYTHON%" -E -c "import sys,sysconfig; print(sys.version); print(sys.executable); print(sysconfig.get_platform()); sys.exit(sys.prefix == sys.base_prefix)" >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto incomplete_venv
"%VENV_PYTHON%" -E -c "%SUPPORTED%" >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto incomplete_venv
"%VENV_PYTHON%" -E -m pip --version >> "%SETUP_LOG%" 2>&1
if not errorlevel 1 goto install
echo Bootstrapping pip in .venv...
"%VENV_PYTHON%" -E -m ensurepip --upgrade >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto pip_failed
"%VENV_PYTHON%" -E -m pip --version >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto pip_failed

:install
echo Checking and installing runtime dependencies. See setup.log for progress.
"%VENV_PYTHON%" -E -m pip --disable-pip-version-check install --only-binary=:all: -r requirements.txt >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto dependencies_failed
"%VENV_PYTHON%" -E -c "from PySide6.QtWidgets import QApplication; from PySide6.QtNetwork import QNetworkAccessManager; print('Qt imports succeeded')" >> "%SETUP_LOG%" 2>&1
if errorlevel 1 goto imports_failed
echo Setup complete. Run launch_aquaria.bat to start.
echo Ollama and its models are separate installations. See README.md.
if not defined AQUARIA_NONINTERACTIVE pause
exit /b 0

:python_failed
echo Python discovery failed. Use CPython 3.10 through 3.15 for Windows x64 or ARM64.
echo Run from an activated Conda prompt or pass a quoted path to python.exe.
goto show_error

:venv_failed
echo Python was found, but creating .venv failed.
goto show_error

:incomplete_venv
echo The existing .venv is incomplete, broken or incompatible.
echo Keep it as a backup under a different name, then rerun setup.
goto show_error

:pip_failed
echo Python runs, but pip could not be bootstrapped in .venv.
goto show_error

:dependencies_failed
echo pip could not install the runtime dependencies. Check the package error in setup.log.
goto show_error

:imports_failed
echo Dependencies installed, but the required Qt modules could not load.
goto show_error

:show_error
echo Review setup.log in the project folder for the underlying error.
:failed
if not defined AQUARIA_NONINTERACTIVE pause
exit /b 1
