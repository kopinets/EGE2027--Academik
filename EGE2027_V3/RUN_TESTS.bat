@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
set "LOG=%~dp0T3.log"
set /a TOTAL=0
set /a FAILURES=0

> "%LOG%" echo EGE2027 V4 - owner T3 log
>> "%LOG%" echo Started: %DATE% %TIME%
>> "%LOG%" echo Working directory: %CD%
>> "%LOG%" echo Expected runtime: Python 3.12
>> "%LOG%" echo.

echo ============================================================
echo EGE2027 V4 - SELF CHECK
echo Log: "%LOG%"
echo ============================================================
echo.

call :run "Python 3.12" "py -3.12 --version"
call :run "compileall" "py -3.12 -m compileall -q ."
call :run "stdlib lint" "py -3.12 tools/lint_stdlib.py"
call :run "unittest discover" "py -3.12 -m unittest discover -s tests -v"
call :run "CLI selftest" "py -3.12 EGE2027.py --selftest"
call :run "CLI smoke" "py -3.12 EGE2027.py --smoke"
call :run "CLI catalog" "py -3.12 EGE2027.py catalog"
call :run "test inventory (informational until >=400)" "py -3.12 tools/test_inventory.py tests --minimum 400"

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
    echo NOTE: inspect T3.log; inventory is informational and reports its real count.
) else (
    echo STATUS: FAIL - inspect T3.log and attach it in chat.
)
echo ============================================================
echo.
pause
exit /b 0

:run
set "STEP=%~1"
set "CMD=%~2"
set /a TOTAL+=1
echo [RUN] !STEP!
>> "%LOG%" echo.
>> "%LOG%" echo [RUN] !STEP!
>> "%LOG%" echo COMMAND: !CMD!
call !CMD! >> "%LOG%" 2>&1
set "RC=!ERRORLEVEL!"
if "!RC!"=="0" (
    echo [PASS] !STEP!
    >> "%LOG%" echo [PASS] !STEP! ^(exit !RC!^)
) else (
    set /a FAILURES+=1
    echo [FAIL] !STEP! ^(exit !RC!^)
    >> "%LOG%" echo [FAIL] !STEP! ^(exit !RC!^)
)
exit /b 0
