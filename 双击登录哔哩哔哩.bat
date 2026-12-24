@echo off
chcp 65001 >nul
cd /d %~dp0
echo 用手机哔哩哔哩 App 扫一下下面的二维码，确认登录就可以啦。
echo 这是登录您自己的账号，登录状态只存在这台电脑上。
echo.
.venv\Scripts\bili login
echo.
echo 登录完成！关掉这个窗口，回到页面点「开始查找视频」吧。
pause
