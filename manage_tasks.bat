@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set TASK_NAME=AI-Daily-Report

:menu
cls
echo ========================================
echo    🤖 AI 日报 — 定时任务管理
echo ========================================
echo.
echo 当前任务: %TASK_NAME%
echo.

:: Query task status
schtasks /query /tn "%TASK_NAME%" /fo list 2>nul | findstr /i "Status Next"
if %errorlevel% neq 0 (
    echo   状态: 未创建
    echo.
    echo   [1] 创建每日定时任务（每天 08:00）
    echo   [2] 仅运行一次（不创建定时任务）
    echo   [0] 退出
    echo ========================================
    choice /c 120 /n /m "请选择: "
    if errorlevel 3 goto :eof
    if errorlevel 2 goto :run_once
    if errorlevel 1 goto :create_task
    goto :eof
)

echo.
echo   [1] 立即运行一次
echo   [2] 暂停任务
echo   [3] 启用任务
echo   [4] 删除任务
echo   [5] 查看最近日志
echo   [0] 退出
echo ========================================
choice /c 123450 /n /m "请选择: "
if errorlevel 6 goto :eof
if errorlevel 5 goto :view_logs
if errorlevel 4 goto :delete_task
if errorlevel 3 goto :enable_task
if errorlevel 2 goto :disable_task
if errorlevel 1 goto :run_now
goto :eof

:create_task
echo.
echo 正在创建定时任务: 每天 08:00 执行...
schtasks /create /tn "%TASK_NAME%" /tr "D:\codingProjects\ai-daily-report\run_daily.bat" /sc daily /st 08:00 /f
if %errorlevel% equ 0 (
    echo 创建成功！每天 08:00 自动运行。
) else (
    echo 创建失败，请以管理员身份运行。
)
pause
goto :menu

:run_now
echo.
echo 正在执行日报生成...
call "D:\codingProjects\ai-daily-report\run_daily.bat"
echo.
echo 执行完成。
pause
goto :menu

:run_once
echo.
echo 正在采集数据并生成日报...
echo.
cd /d D:\codingProjects\ai-daily-report

:: Get today's date in ISO format via PowerShell
for /f %%i in ('powershell -Command "Get-Date -Format yyyy-MM-dd"') do set TODAY=%%i

:: Step 1 — Collect
echo [1/2] 采集数据...
python main.py --date %TODAY% --quiet 2>&1
if %errorlevel% neq 0 echo 采集完成（有部分错误，继续）
echo.

:: Step 2 — Generate report
echo [2/2] 生成日报...
claude -p "运行 python D:/codingProjects/ai-daily-report/main.py --date %TODAY% --quiet 采集数据，读取 data/%TODAY%-collector-results.json 文件中的全部条目。对重要文章（尤其是 rss 源的 url）做 WebSearch 或 WebFetch 获取详细内容，翻译为通顺的中文摘要。按照 output/ 目录下最新的日报 HTML 的风格（侧边栏/顶部Tab/今日速览/重要性分级），生成完整日报 HTML 到 output/%TODAY%-ai-daily-report.html。全部内容都要有详细中文摘要而非仅标题链接。今天日期为 %TODAY%。"
if %errorlevel% neq 0 (
    echo 日报生成出错，请检查。
    pause
    goto :menu
)

:: Step 3 — Notify
echo.
echo [3/3] 弹出通知...
start pythonw notify.py --date %TODAY%

echo.
echo 完成！
pause
goto :menu

:disable_task
echo.
schtasks /change /tn "%TASK_NAME%" /disable
echo 已暂停。任务不会在下次计划时间运行。
pause
goto :menu

:enable_task
echo.
schtasks /change /tn "%TASK_NAME%" /enable
echo 已启用。
pause
goto :menu

:delete_task
echo.
echo 确认删除定时任务 %TASK_NAME%？(y/n)
choice /c yn /n
if errorlevel 2 goto :menu
schtasks /delete /tn "%TASK_NAME%" /f
echo 已删除。
pause
goto :menu

:view_logs
echo.
echo 最近 5 条日志:
echo ========================================
dir /b /o-d D:\codingProjects\ai-daily-report\logs\*.log 2>nul | (set /a count=0 & for /f "delims=" %%f in ('more') do (
    set /a count+=1
    if !count! leq 5 echo %%f
))
echo ========================================
echo.
set /p LOG_FILE="输入日志文件名查看（回车返回）: "
if "%LOG_FILE%"=="" goto :menu
if exist "D:\codingProjects\ai-daily-report\logs\%LOG_FILE%" (
    type "D:\codingProjects\ai-daily-report\logs\%LOG_FILE%"
) else (
    echo 文件不存在。
)
pause
goto :menu
