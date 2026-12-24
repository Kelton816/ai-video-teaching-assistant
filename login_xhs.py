# -*- coding: utf-8 -*-
"""小红书扫码登录（轻量版）。

用 xiaohongshu-cli 的纯 HTTP 二维码流程，不走浏览器辅助流程，
避免第一次登录时下载 1.3GB 的浏览器组件。
登录状态只保存在这台电脑上。
"""
import sys


def main():
    try:
        from xhs_cli.qr_login import qrcode_login
    except ImportError:
        print("还没有安装好，请先双击「双击安装.bat」。")
        return 1
    try:
        qrcode_login(prefer_browser_assisted=False,
                     on_status=lambda m: print(m, flush=True))
    except Exception as exc:  # 网络/过期等，给老师一句人话
        print(f"\n登录没成功（{exc}）。")
        print("请检查网络后，再双击一次这个文件重新扫码。")
        return 1
    print("\n登录完成！关掉这个窗口，回到页面点「开始查找视频」吧。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
