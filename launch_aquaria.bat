@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 (
    echo Could not enter the project folder.
    goto failed
)
if not exist "main.py" (
    echo main.py is missing. Extract the full source package.
    goto failed
)
if not exist ".venv\Scripts\python.exe" (
    echo The project interpreter is missing. Run setup_windows.bat.
    goto failed
)
".venv\Scripts\python.exe" -E -c "from PySide6.QtWidgets import QApplication; from PySide6.QtNetwork import QNetworkAccessManager"
if errorlevel 1 (
    echo Launch preflight failed. Read the Python or Qt error above, then check setup_windows.bat.
    goto failed
)
".venv\Scripts\python.exe" -E "main.py" %*
if errorlevel 1 (
    echo Aquaria exited with an error. Review the output above.
    goto failed
)
exit /b 0

:failed
if not defined AQUARIA_NONINTERACTIVE pause
exit /b 1
