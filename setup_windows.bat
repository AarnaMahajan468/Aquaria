@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto folder_failed
set "AQUARIA_SETUP_LOG=%~dp0setup.log"
> "%AQUARIA_SETUP_LOG%" echo Aquaria setup diagnostics
if errorlevel 1 goto log_failed
if exist ".venv\Scripts\python.exe" goto validate_venv

echo Looking for a supported 64-bit Python installation...
py -3 -c "import sys, struct; sys.exit(not ((3, 10) <= sys.version_info[:2] < (3, 16) and struct.calcsize('P') == 8))" >> "%AQUARIA_SETUP_LOG%" 2>&1
if not errorlevel 1 goto create_with_py
python -c "import sys, struct; sys.exit(not ((3, 10) <= sys.version_info[:2] < (3, 16) and struct.calcsize('P') == 8))" >> "%AQUARIA_SETUP_LOG%" 2>&1
if not errorlevel 1 goto create_with_python
goto python_failed

:create_with_py
echo Creating the Aquaria environment...
py -3 -m venv .venv >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto venv_failed
goto validate_venv

:create_with_python
echo Creating the Aquaria environment...
python -m venv .venv >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto venv_failed

:validate_venv
".venv\Scripts\python.exe" -c "import sys, struct; print('Python:', sys.version); print('Executable:', sys.executable); print('Bits:', struct.calcsize('P') * 8); sys.exit(not ((3, 10) <= sys.version_info[:2] < (3, 16) and struct.calcsize('P') == 8))" >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto existing_venv_failed
".venv\Scripts\python.exe" -m pip --version >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto pip_failed
echo Installing dependencies. This may take a few minutes.
echo Progress and any errors are recorded in setup.log in this folder.
".venv\Scripts\python.exe" -m pip install -r requirements.txt >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto dependencies_failed
".venv\Scripts\python.exe" -c "from PySide6.QtWidgets import QApplication; from PySide6.QtNetwork import QNetworkAccessManager; print('Qt imports succeeded')" >> "%AQUARIA_SETUP_LOG%" 2>&1
if errorlevel 1 goto imports_failed
echo.
echo Setup complete. Double-click launch_aquaria.bat to start.
echo Ollama and its models are separate: see README.md.
pause
exit /b 0

:python_failed
echo.
echo No supported Python was found through the py or python commands.
echo Aquaria's dependency accepts 64-bit Python 3.10 through 3.15.
echo If you use Anaconda, open Anaconda Prompt, change to this folder,
echo and run setup_windows.bat there. Otherwise install 64-bit Python 3.12.
goto show_error

:venv_failed
echo.
echo Python was found, but creating the environment failed.
echo Extract the whole ZIP into a writable folder and check the error below.
goto show_error

:existing_venv_failed
echo.
echo The existing .venv is broken or uses an unsupported Python version.
echo Keep it as a backup and try setup in a freshly extracted project folder.
goto show_error

:pip_failed
echo.
echo Python runs, but pip is missing or broken inside .venv.
echo The error below will help identify how to repair it.
goto show_error

:dependencies_failed
echo.
echo Python runs, but installing a dependency failed.
echo This is not automatically a Python-version problem.
echo Check the package-download error below before installing another Python.
goto show_error

:imports_failed
echo.
echo Dependencies installed, but Qt could not load.
echo Please share the import or DLL error shown below.
goto show_error

:show_error
echo.
type "%AQUARIA_SETUP_LOG%"
echo.
echo Please share the last error lines above, or attach setup.log.
pause
exit /b 1

:folder_failed
echo Could not access the project folder. Extract the ZIP locally first.
pause
exit /b 1

:log_failed
echo Could not write setup.log. Extract the ZIP into a writable local folder.
pause
exit /b 1
