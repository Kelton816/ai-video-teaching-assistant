@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
echo ============================================
echo   AI Video Teaching Assistant - Installing
echo   Everything is automatic. Please wait,
echo   do not close this window.
echo ============================================
echo.
call :findpython
if defined PY goto havepython
echo [1/4] Python not found. Downloading Python automatically...
set "PYEXE=%TEMP%\python-3.12.10-amd64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; try{ Invoke-WebRequest -Uri 'https://registry.npmmirror.com/-/binary/python/3.12.10/python-3.12.10-amd64.exe' -OutFile '%TEMP%\python-3.12.10-amd64.exe' -UseBasicParsing }catch{ Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile '%TEMP%\python-3.12.10-amd64.exe' -UseBasicParsing }"
if not exist "%PYEXE%" goto downloadfailed
echo [2/4] Installing Python silently, please wait...
"%PYEXE%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0
call :findpython
if not defined PY goto downloadfailed
:havepython
echo Python found:
"%PY%" --version
if errorlevel 1 goto downloadfailed
if exist ".venv\Scripts\python.exe" goto deps
echo [3/4] Preparing environment...
"%PY%" -m venv .venv
if errorlevel 1 goto failed
:deps
echo [4/4] Installing search tools, please wait...
".venv\Scripts\python.exe" -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if not errorlevel 1 goto verify
echo Mirror failed, retrying with official source...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:verify
if not exist ".venv\Scripts\bili.exe" goto failed
if not exist ".venv\Scripts\xhs.exe" goto failed
echo Creating desktop shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $name='AI'+[char]0x667A+[char]0x80FD+[char]0x67E5+[char]0x627E+[char]0x5B66+[char]0x4E60+[char]0x89C6+[char]0x9891; $bat=Get-ChildItem -LiteralPath '%~dp0' -Filter *.bat | Where-Object { (Get-Content -LiteralPath $_.FullName -Raw) -match 'app\.py' } | Select-Object -First 1; if($bat){ $s=(New-Object -ComObject WScript.Shell).CreateShortcut($d+'\'+$name+'.lnk'); $s.TargetPath=$bat.FullName; $s.WorkingDirectory='%~dp0'; $s.Save() }"
echo.
echo ============================================
echo   Install finished successfully!
echo   Next steps:
echo   1. Double-click the Bilibili login file,
echo      scan QR code with your phone.
echo   2. Double-click the Xiaohongshu login file,
echo      scan QR code with your phone.
echo   3. Use the desktop icon to start.
echo ============================================
pause
exit /b 0
:findpython
set PY=
where py >nul 2>nul
if not errorlevel 1 set PY=py
if defined PY exit /b 0
where python >nul 2>nul
if not errorlevel 1 set PY=python
if defined PY exit /b 0
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if defined PY exit /b 0
for /d %%D in ("C:\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if defined PY exit /b 0
for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
exit /b 0
:downloadfailed
echo.
echo Could not download or install Python automatically.
echo Please check the internet connection, then
echo double-click this install file again.
echo If it still fails, screenshot this window.
pause
exit /b 1
:failed
echo.
echo Install failed. Please screenshot this
echo whole window and send it for help.
pause
exit /b 1
