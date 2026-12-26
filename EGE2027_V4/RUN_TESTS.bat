@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
set "LOG=%~dp0T3.log"
set /a TOTAL=0
set /a FAILURES=0

powershell -NoProfile -Command "$enc = New-Object System.Text.UTF8Encoding($true); $header = @('EGE2027 V4 - owner T3 log', ('Started: ' + (Get-Date -Format 'dd.MM.yyyy HH:mm:ss')), ('Working directory: ' + (Get-Location).Path), 'Expected runtime: Python 3.12', ''); [System.IO.File]::WriteAllLines($env:LOG, $header, $enc)"

echo ============================================================
echo EGE2027 V4 - SELF CHECK
echo Log: "%LOG%"
echo ============================================================
echo.

call :run "Python 3.12" "py -3.12 --version"
call :run "compileall" "py -3.12 -m compileall -q ."
call :run "stdlib lint" "py -3.12 tools/lint_stdlib.py"
call :run "guarded unittest (25s per test)" "py -3.12 tools/test_runner.py"
call :run "solves.log JSONL write/read" "py -3.12 -m unittest tests.test_solves_log -v"
call :run "CLI smoke" "py -3.12 EGE2027.py --smoke"
call :run "CLI catalog" "py -3.12 EGE2027.py catalog --exam approved2027"
call :run "test inventory (strict >=400)" "py -3.12 tools/test_inventory.py tests --minimum 480 --strict"

>> "%LOG%" echo.
>> "%LOG%" echo ============================================================
>> "%LOG%" echo SUMMARY
>> "%LOG%" echo Steps: !TOTAL!
>> "%LOG%" echo Failed steps: !FAILURES!
>> "%LOG%" echo Finished: %DATE% %TIME%

echo.
echo ============================================================
echo RESULTS: !TOTAL! checks, !FAILURES! failed
echo Full log: "%LOG%"
if !FAILURES! EQU 0 (
    echo STATUS: PASS - all executed commands returned exit code 0
    echo NOTE: inspect T3.log; strict inventory below 400 makes this run FAIL.
) else (
    echo STATUS: FAIL - inspect T3.log and attach it in chat.
)
echo ============================================================
echo.
pause
if !FAILURES! GTR 0 (
    endlocal
    exit /b 1
)
endlocal
exit /b 0

:run
set "STEP=%~1"
set "CMD=%~2"
set /a TOTAL+=1
echo [RUN] !STEP!
>> "%LOG%" echo.
>> "%LOG%" echo [RUN] !STEP!
>> "%LOG%" echo COMMAND: !CMD!
set "STEPLOG=%TEMP%\EGE2027_T3_!RANDOM!_!RANDOM!.tmp"
call !CMD! > "!STEPLOG!" 2>&1
set "RC=!ERRORLEVEL!"
if exist "!STEPLOG!" (
    type "!STEPLOG!"
    type "!STEPLOG!" >> "%LOG%"
    del /q "!STEPLOG!" >nul 2>nul
)
if "!RC!"=="0" (
    echo [PASS] !STEP!
    >> "%LOG%" echo [PASS] !STEP! ^(exit !RC!^)
) else (
    set /a FAILURES+=1
    echo [FAIL] !STEP! ^(exit !RC!^)
    >> "%LOG%" echo [FAIL] !STEP! ^(exit !RC!^)
)
exit /b 0
