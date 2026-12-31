@echo off
rem Sets up FluxCore on first use, or when its libraries change, then opens it in the browser.
cd /d "%~dp0"
fc requirements.txt ".venv\installed.txt" >nul 2>&1
if errorlevel 1 (
    echo Setting up FluxCore. This needs an internet connection and can take a few minutes.
    if not exist ".venv\Scripts\python.exe" py -m venv .venv || goto failed
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
    copy /y requirements.txt ".venv\installed.txt" >nul || goto failed
)
".venv\Scripts\python.exe" -m webapp %*
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo FluxCore could not start. Read the message above.
echo If "py" was not found, install Python 3.12 from https://www.python.org/downloads/
if not defined FLUXCORE_NO_PAUSE pause
exit /b 1
