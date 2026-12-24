# -*- coding: utf-8 -*-
"""AI智能查找学习视频辅助教学系统 —— 本地小服务器。

只用 Python 标准库。双击启动后在浏览器打开 http://127.0.0.1:8765
学生资料只在本机处理；只有搜索词会发给哔哩哔哩 / 小红书。
"""
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

import dictionary
import favorites
import profiles
import search_adapters

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("AI_VIDEO_PORT", "8765"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # 安静一点，不刷屏
        pass

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            path = os.path.join(BASE, "static", "index.html")
            try:
                with open(path, "rb") as f:
                    body = f.read()
            except OSError:
                self._send_json({"ok": False, "error": "页面文件不见了"}, 500)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == "/api/favorites":
            sid = parse_qs(parsed.query).get("student_id", [None])[0]
            self._send_json({"ok": True, "groups": favorites.list_favorites_grouped(student_id=sid)})
        elif parsed.path == "/api/students":
            self._send_json({"ok": True, "students": profiles.list_students()})
        elif parsed.path.startswith("/api/students/"):
            sid = parsed.path.rsplit("/", 1)[-1]
            stats = profiles.student_stats(sid)
            if stats is None:
                self._send_json({"ok": False, "error": "找不到这个学生"}, 404)
            else:
                stats["favorites"] = favorites.list_favorites_grouped(student_id=sid)
                self._send_json({"ok": True, "student": stats})
        elif parsed.path == "/api/status":
            self._send_json({"ok": True, "platforms": search_adapters.cli_status()})
        else:
            self._send_json({"ok": False, "error": "找不到这个页面"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        data = self._read_json()
        if parsed.path == "/api/search":
            plan = dictionary.build_search_plan(
                data.get("grade", ""), data.get("level", ""), data.get("weakness", ""))
            if data.get("demo"):
                self._send_json({"ok": True, "demo": True, "plan": plan,
                                 "videos": search_adapters.demo_videos(plan),
                                 "errors": {}, "feedback_influenced": False})
                return
            # 学生姓名可选：填了才建/用档案；同姓氏已有档案时先让老师确认，不默默合并
            student_id = data.get("student_id", "")
            if not student_id and (data.get("student_name") or "").strip():
                stu, state = profiles.resolve_student(
                    data["student_name"], plan["grade"],
                    use_existing=bool(data.get("use_existing_student")))
                if state == "conflict":
                    self._send_json({
                        "ok": False, "conflict": True,
                        "message": "这个姓氏已经有一位小朋友了",
                        "existing": {"id": stu["id"], "nickname": stu["nickname"],
                                     "grade": stu["grade"],
                                     "search_count": len(stu.get("searches", []))},
                        "plan": plan}, 409)
                    return
                if stu:
                    student_id = stu["id"]
            status = search_adapters.cli_status()
            videos, errors = search_adapters.search_platforms(plan["keywords"], status)
            student = profiles.get_student(student_id) if student_id else None
            feedback = student.get("feedback", []) if student else None
            ranked, influenced = search_adapters.rank_videos(
                videos, plan, limit=36, feedback=feedback)
            if student:
                profiles.record_search(student["id"], plan, ranked)
            self._send_json({"ok": True, "demo": False, "plan": plan,
                             "videos": ranked, "errors": errors,
                             "platforms": status,
                             "feedback_influenced": influenced,
                             "student_id": student_id})
        elif parsed.path == "/api/favorites":
            item, err = favorites.add_favorite(
                data.get("title", ""), data.get("url", ""),
                grade=data.get("grade", ""), subject=data.get("subject", ""),
                topic=data.get("topic", ""), source=data.get("source", ""),
                student_id=data.get("student_id", ""))
            self._send_json({"ok": item is not None, "item": item, "message": err})
        elif parsed.path == "/api/students":
            student, err = profiles.create_student(
                data.get("nickname", ""), data.get("grade", "一年级"))
            self._send_json({"ok": student is not None,
                             "student": ({"id": student["id"],
                                          "nickname": student["nickname"],
                                          "grade": student["grade"]}
                                         if student else None),
                             "message": err})
        elif parsed.path == "/api/students/resolve":
            stu, state = profiles.resolve_student(
                data.get("name", ""), data.get("grade", "一年级"),
                use_existing=bool(data.get("use_existing")))
            self._send_json({"ok": state in ("created", "existing"),
                             "state": state,
                             "student": ({"id": stu["id"], "nickname": stu["nickname"],
                                          "grade": stu["grade"]} if stu else None),
                             "message": ("这个姓氏已经有一位小朋友了"
                                         if state == "conflict" else None)},
                            409 if state == "conflict" else 200)
        elif parsed.path == "/api/feedback":
            ok = profiles.add_feedback(
                data.get("student_id", ""), data.get("video", {}),
                data.get("verdict", ""), subject=data.get("subject", ""),
                topic=data.get("topic", ""))
            self._send_json({"ok": ok})
        else:
            self._send_json({"ok": False, "error": "找不到这个页面"}, 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/students/"):
            sid = parsed.path.rsplit("/", 1)[-1]
            removed = profiles.delete_student(sid)
            fav_removed = favorites.remove_by_student(sid)
            self._send_json({"ok": removed > 0, "removed": removed,
                             "favorites_removed": fav_removed})
        elif parsed.path == "/api/favorites":
            url = unquote(parse_qs(parsed.query).get("url", [""])[0])
            removed = favorites.remove_favorite(url)
            self._send_json({"ok": True, "removed": removed})
        else:
            self._send_json({"ok": False, "error": "找不到这个页面"}, 404)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}"
    print("=" * 52)
    print("  AI智能查找学习视频辅助教学系统 已经打开啦 ♡")
    print(f"  浏览器会自动打开：{url}")
    print("  用完之后，关掉这个黑色窗口就可以啦。")
    print("=" * 52)
    if os.environ.get("AI_VIDEO_NO_BROWSER") != "1":
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
