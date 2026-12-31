@echo off
rem Sets up FluxCore on first use, then opens it in the browser.
cd /d "%~dp0"
if not exist ".venv\installed.txt" (
    echo Setting up FluxCore. This happens once and needs an internet connection.
    py -m venv .venv || goto failed
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
    echo done> ".venv\installed.txt"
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
