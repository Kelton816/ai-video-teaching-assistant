@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
echo Not installed yet. Please double-click the install file first.
pause
exit /b 1
:run
echo Scan the QR code with Xiaohongshu app on your phone.
echo This logs in YOUR account, only on this computer.
echo.
".venv\Scripts\python.exe" login_xhs.py
echo.
echo Done. Close this window and start searching.
pause
