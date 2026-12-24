# -*- coding: utf-8 -*-
"""学生档案：本地 JSON，只存昵称/代号，不上传、不回传任何数据。

记录每次查找（日期、年级、程度、薄弱点、关键词、展示结果）和
老师对推荐视频的「相符 / 不相符」反馈，慢慢积累出学生的画像。
"""
import json
import os
import threading
import time
import uuid
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
STUDENTS_FILE = os.path.join(DATA_DIR, "students.json")
_lock = threading.Lock()


def _load():
    try:
        with open(STUDENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {"students": []}
    except (OSError, ValueError):
        return {"students": []}


def _save(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = STUDENTS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STUDENTS_FILE)


def list_students():
    return [{"id": s["id"], "nickname": s["nickname"], "grade": s["grade"],
             "search_count": len(s.get("searches", []))}
            for s in _load()["students"]]


def create_student(nickname, grade):
    nickname = (nickname or "").strip()[:20]
    if not nickname:
        return None, "请先给学生起个昵称或代号，比如 A小朋友"
    with _lock:
        data = _load()
        for s in data["students"]:
            if s["nickname"] == nickname:
                return s, "已经有这个学生啦，直接选他就可以"
        student = {"id": uuid.uuid4().hex[:12], "nickname": nickname,
                   "grade": grade, "created_at": int(time.time()),
                   "searches": [], "feedback": []}
        data["students"].append(student)
        _save(data)
        return student, None


def get_student(student_id):
    for s in _load()["students"]:
        if s["id"] == student_id:
            return s
    return None


def record_search(student_id, plan, videos):
    """记录一次真实查找（示例模式不记录，避免污染统计）。"""
    with _lock:
        data = _load()
        for s in data["students"]:
            if s["id"] == student_id:
                s.setdefault("searches", []).append({
                    "date": time.strftime("%Y-%m-%d %H:%M"),
                    "grade": plan["grade"], "level": plan["level"],
                    "weakness": plan["weakness"], "subject": plan["subject"],
                    "topic": plan["topic"], "keywords": plan["keywords"],
                    "results": [{"title": v["title"], "url": v["url"],
                                 "source": v["source"]} for v in videos],
                })
                if plan["grade"]:
                    s["grade"] = plan["grade"]
                _save(data)
                return True
    return False


def add_feedback(student_id, video, verdict, subject="", topic=""):
    """verdict: 'good'（相符）或 'bad'（不相符）。同一视频改主意就覆盖。"""
    if verdict not in ("good", "bad"):
        return False
    with _lock:
        data = _load()
        for s in data["students"]:
            if s["id"] == student_id:
                fb = [f for f in s.setdefault("feedback", [])
                      if f["url"] != video.get("url")]
                fb.append({
                    "url": video.get("url", ""), "title": video.get("title", ""),
                    "source": video.get("source", ""),
                    "author": video.get("author", ""),
                    "duration_sec": video.get("duration_sec"),
                    "subject": subject, "topic": topic, "verdict": verdict,
                    "added_at": int(time.time()),
                })
                s["feedback"] = fb
                _save(data)
                return True
    return False


def student_stats(student_id):
    """统计：学科/主题分布、时间线、建议方向。"""
    s = get_student(student_id)
    if not s:
        return None
    searches = s.get("searches", [])
    subject_counts = Counter(x["subject"] for x in searches if x.get("subject"))
    topic_counts = Counter(x["topic"] for x in searches if x.get("topic"))
    weakness_counts = Counter(x["weakness"] for x in searches if x.get("weakness"))
    feedback = s.get("feedback", [])
    good = sum(1 for f in feedback if f["verdict"] == "good")
    bad = sum(1 for f in feedback if f["verdict"] == "bad")

    suggestion = ""
    if searches:
        top_topic, top_n = topic_counts.most_common(1)[0]
        recent = searches[-1]
        suggestion = (f"{s['nickname']}最近一共查找了 {len(searches)} 次，"
                      f"最常出现的是「{top_topic}」（{top_n} 次）。")
        if recent["topic"] != top_topic:
            suggestion += f"最近一次在看「{recent['topic']}」。"
        suggestion += (f"建议接下来先集中补「{top_topic}」，"
                       f"等这一块顺了，再看其他薄弱点，方向会越来越清楚哦。")
    else:
        suggestion = (f"{s['nickname']}还没有查找记录。在首页选好他，"
                      f"查几次视频，这里就会慢慢画出他的学习画像啦。")

    return {
        "id": s["id"], "nickname": s["nickname"], "grade": s["grade"],
        "search_count": len(searches),
        "subject_distribution": [{"name": k, "count": v}
                                 for k, v in subject_counts.most_common()],
        "topic_distribution": [{"name": k, "count": v}
                               for k, v in topic_counts.most_common(8)],
        "weakness_distribution": [{"name": k, "count": v}
                                  for k, v in weakness_counts.most_common(8)],
        "timeline": list(reversed(searches[-20:])),
        "feedback_summary": {"good": good, "bad": bad},
        "suggestion": suggestion,
    }


def resolve_student(name, grade, use_existing=False):
    """按老师输入的姓名/姓氏找或建档案。

    返回 (student_or_None, status)：
    - "created"：新建了档案
    - "existing"：老师确认就是已有这位，继续用他的档案
    - "conflict"：已有同名/同姓氏档案，需要老师二选一，不能默默合并
    """
    name = (name or "").strip()[:20]
    if not name:
        return None, "no_name"
    with _lock:
        data = _load()
        for s in data["students"]:
            if s["nickname"] == name:
                if use_existing:
                    return s, "existing"
                return s, "conflict"
        student = {"id": uuid.uuid4().hex[:12], "nickname": name,
                   "grade": grade, "created_at": int(time.time()),
                   "searches": [], "feedback": []}
        data["students"].append(student)
        _save(data)
        return student, "created"


def delete_student(student_id):
    """删除整个学生档案（历史+反馈）。收藏由调用方一并删。"""
    with _lock:
        data = _load()
        kept = [s for s in data["students"] if s["id"] != student_id]
        removed = len(data["students"]) - len(kept)
        data["students"] = kept
        _save(data)
        return removed
