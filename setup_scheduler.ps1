# setup_scheduler.ps1 - Configure Windows Task Scheduler for daily AI report generation
#
# Usage:
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#   & "D:\codingProjects\ai-daily-report-plugin\setup_scheduler.ps1"
#   & "D:\codingProjects\ai-daily-report-plugin\setup_scheduler.ps1" -Hour 7 -Minute 30
#   & "D:\codingProjects\ai-daily-report-plugin\setup_scheduler.ps1" -Remove

param(
    [int]$Hour = 8,
    [int]$Minute = 0,
    [switch]$Remove
)

$TaskName = "AI Daily Report"
$ScriptDir = "D:\codingProjects\ai-daily-report-plugin"
$BatchFile = "$ScriptDir\run_daily.bat"

if ($Remove) {
    Write-Host "Removing scheduled task: $TaskName ..."
    try {
        Unregister-ScheduledTask -TaskName "$TaskName" -Confirm:$false -ErrorAction Stop
        Write-Host "  Task removed successfully."
    } catch {
        Write-Host "  Task not found or already removed."
    }
    exit 0
}

if (-not (Test-Path $BatchFile)) {
    Write-Host "ERROR: Batch file not found: $BatchFile"
    exit 1
}

# Remove existing task if any
try {
    Unregister-ScheduledTask -TaskName "$TaskName" -Confirm:$false -ErrorAction SilentlyContinue
} catch {}

# Create scheduled task
$timeStr = ("{0:D2}:{1:D2}" -f $Hour, $Minute)
Write-Host "Creating scheduled task: $TaskName"
Write-Host "  Run at: $timeStr every day"
Write-Host "  Command: $BatchFile"

$Action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$BatchFile`"" -WorkingDirectory $ScriptDir
$Trigger = New-ScheduledTaskTrigger -Daily -At $timeStr
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RunOnlyIfNetworkAvailable:$false

try {
    Register-ScheduledTask -TaskName "$TaskName" -Action $Action -Trigger $Trigger -Settings $Settings -Description "AI Daily Report auto-generation" -ErrorAction Stop

    Write-Host ""
    Write-Host "=== Scheduled task created ==="
    Write-Host "  Runs daily at $timeStr"
    Write-Host "  Manage via: taskschd.msc"
    Write-Host ""
    Write-Host "  To change time:"
    Write-Host "    & setup_scheduler.ps1 -Hour 7 -Minute 30"
    Write-Host ""
    Write-Host "  To remove:"
    Write-Host "    & setup_scheduler.ps1 -Remove"
} catch {
    Write-Host "ERROR: Failed to create task: $($_.Exception.Message)"
    exit 1
}
