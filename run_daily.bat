@echo off
chcp 65001 >nul
cd /d D:\codingProjects\ai-daily-report-plugin

set PYTHON=C:\Users\A\AppData\Local\Programs\Python\Python311\python.exe
set PYTHONW=C:\Users\A\AppData\Local\Programs\Python\Python311\pythonw.exe
set CLAUDE=C:\Users\A\.local\bin\claude.exe

for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"`) do set DATE=%%i

set PIPELINE_LOG=logs\%DATE%-pipeline.log
set TASK_LOG=logs\%DATE%-task.log

echo [%time:~0,8%] === Start date=%DATE% === > "%TASK_LOG%"

echo [%time:~0,8%] Step 1/5 Collect... >> "%TASK_LOG%"
%PYTHON% scripts/main.py --date %DATE% --quiet >> "%TASK_LOG%" 2>&1
echo [%time:~0,8%] Step 1 exit: %errorlevel% >> "%TASK_LOG%"
if %errorlevel% neq 0 (
    echo [%time:~0,8%] Step 1 FAILED >> "%TASK_LOG%"
    goto :error
)

echo [%time:~0,8%] Step 2/5 Narration... >> "%TASK_LOG%"
%PYTHON% scripts/generate_narration.py --date %DATE% >> "%TASK_LOG%" 2>&1
echo [%time:~0,8%] Step 2 exit: %errorlevel% >> "%TASK_LOG%"
if %errorlevel% neq 0 (
    echo [%time:~0,8%] Step 2 FAILED >> "%TASK_LOG%"
    goto :error
)

echo [%time:~0,8%] Step 3/5 HTML... >> "%TASK_LOG%"
%PYTHON% scripts/run_claude_step.py %DATE% >> "%TASK_LOG%" 2>&1
echo [%time:~0,8%] Step 3 exit: %errorlevel% >> "%TASK_LOG%"
if %errorlevel% neq 0 (
    echo [%time:~0,8%] Step 3 FAILED >> "%TASK_LOG%"
    goto :error
)

echo [%time:~0,8%] Step 4/5 Index... >> "%TASK_LOG%"
%PYTHON% scripts/generate_index.py >> "%TASK_LOG%" 2>&1
echo [%time:~0,8%] Step 4 exit: %errorlevel% >> "%TASK_LOG%"
if %errorlevel% neq 0 (
    echo [%time:~0,8%] Step 4 FAILED >> "%TASK_LOG%"
    goto :error
)

echo [%time:~0,8%] Step 5/5 Notify... >> "%TASK_LOG%"
%PYTHONW% notify.py --date %DATE% >> "%TASK_LOG%" 2>&1
echo [%time:~0,8%] Step 5 exit: %errorlevel% >> "%TASK_LOG%"

echo [%time:~0,8%] === Done === >> "%TASK_LOG%"
goto :eof

:error
echo [%time:~0,8%] === ABORT === >> "%TASK_LOG%"
exit /b 1
