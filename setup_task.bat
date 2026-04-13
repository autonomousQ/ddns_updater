@echo off
:: Creates a Windows Scheduled Task that runs the DDNS updater every 5 minutes.
:: Run this script as Administrator once to register the task.

set SCRIPT=%~dp0ddns_updater.py
set PYTHON=python

echo Registering scheduled task "NoIP-DDNS-Updater"...

schtasks /create ^
  /tn "NoIP-DDNS-Updater" ^
  /tr "%PYTHON% \"%SCRIPT%\" --once" ^
  /sc MINUTE ^
  /mo 5 ^
  /ru SYSTEM ^
  /rl HIGHEST ^
  /f

if %errorlevel%==0 (
    echo Task created successfully.
    echo It will run every 5 minutes under the SYSTEM account.
) else (
    echo Failed to create task. Make sure you are running as Administrator.
)
pause
