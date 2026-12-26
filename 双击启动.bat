@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
echo Not installed yet. Please double-click the install file first.
pause
exit /b 1
:run
set "PATH=%~dp0.venv\Scripts;%PATH%"
".venv\Scripts\python.exe" app.py
echo.
echo Program stopped. Screenshot this window if it was an error.
pause
