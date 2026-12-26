@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% --version || goto nopython

echo Installing requirements (first time only takes longer)...
%PY% -m pip install playwright || goto failed
%PY% -m playwright install chromium || goto failed

set "NAME="
set /p "NAME=Type one chat name to test, or just press Enter for ALL chats: "
if defined NAME (
  %PY% wa_export.py --only "%NAME%"
) else (
  %PY% wa_export.py
)
pause
exit /b

:nopython
echo Python is not installed. Install it from python.org and tick "Add python.exe to PATH".
pause
exit /b 1

:failed
echo Something went wrong. Take a screenshot of this window.
pause
exit /b 1
