@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   AI Video Teaching Assistant - Installing
echo   Please wait a few minutes. Do not close.
echo ============================================
set PY=
where py >nul 2>nul
if not errorlevel 1 set PY=py
if defined PY goto havepy
where python >nul 2>nul
if not errorlevel 1 set PY=python
if defined PY goto havepy
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if defined PY goto havepy
for /d %%D in ("C:\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if defined PY goto havepy
for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if defined PY goto havepy
echo Python not found. Trying to install Python automatically...
where winget >nul 2>nul
if errorlevel 1 goto nopython
winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
where py >nul 2>nul
if not errorlevel 1 set PY=py
if defined PY goto havepy
goto nopython
:havepy
"%PY%" --version
if errorlevel 1 goto nopython
if exist ".venv\Scripts\python.exe" goto installdeps
echo Preparing environment...
"%PY%" -m venv .venv
if errorlevel 1 goto failed
:installdeps
echo Installing search tools...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Creating desktop shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $name='AI'+[char]0x667A+[char]0x80FD+[char]0x67E5+[char]0x627E+[char]0x5B66+[char]0x4E60+[char]0x89C6+[char]0x9891; $bat=Get-ChildItem -LiteralPath '%~dp0' -Filter *.bat | Where-Object { (Get-Content -LiteralPath $_.FullName -Raw) -match 'app\.py' } | Select-Object -First 1; if($bat){ $s=(New-Object -ComObject WScript.Shell).CreateShortcut($d+'\'+$name+'.lnk'); $s.TargetPath=$bat.FullName; $s.WorkingDirectory='%~dp0'; $s.Save() }"
echo.
echo ============================================
echo   Install finished!
echo   Next: double-click the two login files,
echo   scan QR code with your phone to log in.
echo   Then use the desktop icon to start.
echo ============================================
pause
exit /b 0
:nopython
echo.
echo Python is not installed on this computer.
echo Opening the Python download page for you.
echo Install Python, tick "Add python.exe to PATH",
echo then double-click this install file again.
start https://www.python.org/downloads/
pause
exit /b 1
:failed
echo.
echo Install failed. Please take a screenshot
echo of this window and send it for help.
pause
exit /b 1
