@echo off
chcp 65001 >nul
cd /d %~dp0
echo 用手机小红书 App 扫一下下面的二维码，确认登录就可以啦。
echo 这是登录您自己的账号，登录状态只存在这台电脑上。
echo 二维码出来后扫码确认就可以，不用下载大文件。
echo.
.venv\Scripts\python login_xhs.py
echo.
echo 登录完成！关掉这个窗口，回到页面点「开始查找视频」吧。
pause
