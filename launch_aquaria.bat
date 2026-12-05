@echo off
setlocal EnableExtensions DisableDelayedExpansion

pushd "%~dp0" 2>nul
if errorlevel 1 (
    echo Aquaria could not open its project folder.
    pause
    exit /b 1
)

set "AQUARIA_EXIT=1"
if not exist "main.py" (
    echo Aquaria could not find main.py. Keep this launcher in the project folder.
    goto launch_failed
)

set "AQUARIA_CONDA="
for %%I in (conda.bat conda.exe conda.cmd) do (
    if not defined AQUARIA_CONDA set "AQUARIA_CONDA=%%~$PATH:I"
)

for %%I in (
    "%USERPROFILE%\anaconda3"
    "%USERPROFILE%\miniconda3"
    "%LOCALAPPDATA%\anaconda3"
    "%LOCALAPPDATA%\miniconda3"
    "%LOCALAPPDATA%\Programs\Anaconda3"
    "%LOCALAPPDATA%\Programs\Miniconda3"
) do if not defined AQUARIA_CONDA call :find_conda "%%~I"

rem Previously used Conda installations can be registered on a custom drive.
if not defined AQUARIA_CONDA if exist "%USERPROFILE%\.conda\environments.txt" (
    for /f "usebackq delims=" %%I in ("%USERPROFILE%\.conda\environments.txt") do (
        if not defined AQUARIA_CONDA if exist "%%I\envs\aquaria\conda-meta" call :find_conda "%%I"
        if not defined AQUARIA_CONDA if /i "%%~nxI"=="aquaria" call :find_conda "%%I\..\.."
    )
)

if not defined AQUARIA_CONDA (
    echo Aquaria could not find Conda. Open an Anaconda or Miniconda Prompt and try again.
    goto launch_failed
)

call "%AQUARIA_CONDA%" run --no-capture-output -n aquaria python main.py
set "AQUARIA_EXIT=%errorlevel%"
if "%AQUARIA_EXIT%"=="0" goto done

echo.
echo Aquaria could not start or exited with an error. Exit code: %AQUARIA_EXIT%
echo Check the output above and run conda env list to verify the aquaria environment.

:launch_failed
pause

:done
popd
exit /b %AQUARIA_EXIT%

:find_conda
if exist "%~f1\condabin\conda.bat" (
    set "AQUARIA_CONDA=%~f1\condabin\conda.bat"
) else if exist "%~f1\Scripts\conda.exe" (
    set "AQUARIA_CONDA=%~f1\Scripts\conda.exe"
)
exit /b
