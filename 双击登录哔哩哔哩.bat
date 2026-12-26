@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\bili.exe" goto run
echo Not installed yet. Please double-click the install file first.
pause
exit /b 1
:run
echo Scan the QR code with Bilibili app on your phone.
echo This logs in YOUR account, only on this computer.
echo.
".venv\Scripts\bili.exe" login
echo.
echo Done. Close this window and start searching.
pause
