@echo off
chcp 65001 >nul
set PYTHONUTF8=1
setlocal EnableExtensions
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 goto USE_PY
where python >nul 2>nul
if not errorlevel 1 goto USE_PYTHON

echo ERROR: Python 3.10 or newer was not found.
echo Install Python and enable the Python Launcher, or add python.exe to PATH.
pause
exit /b 1

:USE_PY
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto PYTHON_FALLBACK
py -3 EGE2027.py
set "EXIT_CODE=%ERRORLEVEL%"
goto FINISH

:PYTHON_FALLBACK
where python >nul 2>nul
if errorlevel 1 goto PYTHON_ERROR
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto PYTHON_ERROR
python EGE2027.py
set "EXIT_CODE=%ERRORLEVEL%"
goto FINISH

:USE_PYTHON
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto PYTHON_ERROR
python EGE2027.py
set "EXIT_CODE=%ERRORLEVEL%"
goto FINISH

:PYTHON_ERROR
echo ERROR: Python 3.10 or newer is not available.
set "EXIT_CODE=1"

:FINISH
echo.
if not "%EXIT_CODE%"=="0" echo Program exited with code %EXIT_CODE%.
echo Press any key to close this window.
pause >nul
exit /b %EXIT_CODE%
