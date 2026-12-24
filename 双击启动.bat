@echo off
chcp 65001 >nul
cd /d %~dp0
if not exist .venv\Scripts\python.exe (
  echo 还没有安装，先帮您安装一下...
  call 双击安装.bat
  exit /b
)
set PATH=%~dp0.venv\Scripts;%PATH%
.venv\Scripts\python app.py
pause
