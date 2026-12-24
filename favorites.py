# -*- coding: utf-8 -*-
"""我的收藏：只存标题和链接（加分类/排序用的小信息），不下载视频。

数据存在本机 data/favorites.json，不上传任何地方。
"""
import json
import os
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
FAV_FILE = os.path.join(DATA_DIR, "favorites.json")
_lock = threading.Lock()


def _load():
    try:
        with open(FAV_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _save(items):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = FAV_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    os.replace(tmp, FAV_FILE)


def category_of(grade, subject, topic):
    """分类名：年级 · 学科 · 主题。缺哪项就省哪项。"""
    parts = [p for p in (grade, subject, topic) if p]
    return " · ".join(parts) if parts else "未分类"


def add_favorite(title, url, grade="", subject="", topic="", source="", student_id=""):
    title = (title or "").strip()
    url = (url or "").strip()
    if not title or not url:
        return None, "标题或链接为空"
    with _lock:
        items = _load()
        for it in items:
            if it["url"] == url:
                return it, "已经收藏过啦"
        item = {
            "title": title,
            "url": url,
            "category": category_of(grade, subject, topic),
            "grade": grade, "subject": subject, "topic": topic,
            "source": source, "student_id": student_id,
            "added_at": int(time.time()),
        }
        items.append(item)
        _save(items)
        return item, None


def remove_favorite(url):
    with _lock:
        items = _load()
        kept = [it for it in items if it["url"] != url]
        _save(kept)
        return len(items) - len(kept)


GRADE_ORDER = ["小班", "中班", "大班", "一年级", "二年级", "三年级",
               "四年级", "五年级", "六年级"]


def list_favorites_grouped(student_id=None):
    """按分类分组：年级顺序优先，组内最新收藏在前。"""
    items = _load()
    if student_id:
        items = [it for it in items if it.get("student_id") == student_id]

    def sort_key(it):
        g = it.get("grade", "")
        gi = GRADE_ORDER.index(g) if g in GRADE_ORDER else 99
        return (gi, it.get("subject", ""), it.get("topic", ""), -it.get("added_at", 0))

    items.sort(key=sort_key)
    groups = []
    for it in items:
        if groups and groups[-1]["category"] == it["category"]:
            groups[-1]["items"].append(it)
        else:
            groups.append({"category": it["category"], "items": [it]})
    return groups


def remove_by_student(student_id):
    """删除某学生档案时，一并删掉他名下的收藏。"""
    with _lock:
        items = _load()
        kept = [it for it in items if it.get("student_id") != student_id]
        _save(kept)
        return len(items) - len(kept)
