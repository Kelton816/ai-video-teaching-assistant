@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo   AI智能查找学习视频辅助教学系统 - 安装中
echo   第一次安装需要几分钟，请不要关掉这个窗口哦
echo ============================================
where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)
%PY% --version >nul 2>nul
if not %errorlevel%==0 (
  echo 哎呀，这台电脑还没有装 Python。
  echo 请把 README 里的那段话发给豆包，让豆包帮您装，或者先去 python.org 下载安装 Python，记得勾选 Add to PATH。
  pause
  exit /b 1
)
if not exist .venv (
  echo 正在准备运行环境...
  %PY% -m venv .venv
)
echo 正在安装查找工具（哔哩哔哩和小红书）...
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if not %errorlevel%==0 (
  echo 安装没成功，可能是网络问题。可以再双击一次，或者把 README 里的那段话发给豆包帮您装。
  pause
  exit /b 1
)
echo.
echo 正在把启动图标放到桌面上...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\AI智能查找学习视频.lnk'); $s.TargetPath='%~dp0双击启动.bat'; $s.WorkingDirectory='%~dp0'; $s.Save()"
echo 桌面上已经有「AI智能查找学习视频」图标啦，以后双击它就能打开。
echo 安装完成啦！以后双击桌面上的「AI智能查找学习视频」就能用。
echo 第一次用记得先双击「双击登录哔哩哔哩.bat」和「双击登录小红书.bat」扫码登录哦。
echo.
pause
call 双击启动.bat
