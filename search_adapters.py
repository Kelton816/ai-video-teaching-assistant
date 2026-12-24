# -*- coding: utf-8 -*-
"""搜索适配器：调用本机已安装的 bilibili-cli / xiaohongshu-cli。

铁律：只调用搜索/只读命令，永远不点赞、投币、评论、关注、发布。
CLI 没装或没登录时，返回明确状态，不伪造结果。
"""
import json
import os
import re
import shutil
import subprocess

from dictionary import BAD_WORDS

BILI_PIN = "0.6.2"
XHS_PIN = "0.6.4"
TIMEOUT = 40


def _run(cmd, env_extra=None):
    env = dict(os.environ)
    env["OUTPUT"] = "json"
    if env_extra:
        env.update(env_extra)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=TIMEOUT, env=env)
        return p.returncode, p.stdout or "", p.stderr or ""
    except FileNotFoundError:
        return None, "", "not_installed"
    except subprocess.TimeoutExpired:
        return None, "", "timeout"


def cli_status():
    """检查两个 CLI 是否安装、是否登录。只读 status 命令。"""
    result = {}
    for key, exe in (("bilibili", "bili"), ("xiaohongshu", "xhs")):
        path = shutil.which(exe)
        if not path:
            result[key] = {"installed": False, "logged_in": False}
            continue
        code, out, err = _run([exe, "status"])
        logged = (code == 0)
        # xhs status 退出码不确定时，看输出文字兜底
        if key == "xiaohongshu" and not logged:
            if any(w in out for w in ("已登录", "logged in", "Logged in")):
                logged = True
        result[key] = {"installed": True, "logged_in": bool(logged)}
    return result


def _extract_items(payload):
    """从 CLI 的 JSON 输出里宽容地找出视频条目列表。"""
    items = []

    def walk(node):
        if isinstance(node, list):
            dicts = [x for x in node if isinstance(x, dict)]
            if dicts and any(("title" in d or "name" in d) for d in dicts):
                items.extend(dicts)
                return
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            for v in node.values():
                walk(v)

    walk(payload)
    return items


def _parse_duration(value):
    """把各种时长格式统一成秒数（拿不到返回 None）。"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    s = str(value).strip()
    m = re.match(r"^(\d+):(\d{1,2})(?::(\d{1,2}))?$", s)
    if m:
        a, b, c = m.groups()
        if c is not None:
            return int(a) * 3600 + int(b) * 60 + int(c)
        return int(a) * 60 + int(b)
    m = re.match(r"^(\d+)\s*分钟", s)
    if m:
        return int(m.group(1)) * 60
    if s.isdigit():
        return int(s)
    return None


def _normalize(raw, source):
    title = (raw.get("title") or raw.get("name") or "").strip()
    title = re.sub(r"<[^>]+>", "", title)  # B站搜索标题可能带高亮标签
    if not title:
        return None
    url = raw.get("url") or raw.get("link") or raw.get("jump_url") or ""
    if not url:
        bvid = raw.get("bvid") or raw.get("bv_id") or ""
        if source == "哔哩哔哩" and bvid:
            url = f"https://www.bilibili.com/video/{bvid}"
        note_id = raw.get("note_id") or raw.get("id") or ""
        if source == "小红书" and note_id:
            token = raw.get("xsec_token") or ""
            url = f"https://www.xiaohongshu.com/explore/{note_id}"
            if token:
                url += f"?xsec_token={token}&xsec_source=pc_search"
    if not url:
        return None
    if url.startswith("//"):
        url = "https:" + url
    duration = _parse_duration(raw.get("duration") or raw.get("duration_text")
                                or raw.get("length"))
    plays = raw.get("play") or raw.get("view") or raw.get("likes") or raw.get("liked_count") or 0
    try:
        plays = int(str(plays).replace(",", ""))
    except ValueError:
        plays = 0
    author = raw.get("author") or raw.get("up_name") or raw.get("nickname") or ""
    if isinstance(author, dict):
        author = author.get("name") or author.get("nickname") or ""
    return {"title": title, "url": url, "source": source,
            "duration_sec": duration, "plays": plays, "author": str(author)}


def _search_one(exe, args, source):
    code, out, err = _run([exe] + args)
    if code is None:
        return [], err  # not_installed / timeout
    try:
        payload = json.loads(out)
    except (ValueError, TypeError):
        # 输出不是 JSON：多半是未登录提示
        hint = (out + err)
        if any(w in hint for w in ("登录", "login", "cookie", "Cookie", "认证")):
            return [], "not_logged_in"
        return [], "bad_output"
    if isinstance(payload, dict) and payload.get("ok") is False:
        err_info = payload.get("error") or {}
        code_name = str(err_info.get("code", ""))
        if "auth" in code_name or "login" in code_name:
            return [], "not_logged_in"
        return [], "bad_output"
    videos = []
    for raw in _extract_items(payload):
        v = _normalize(raw, source)
        if v:
            videos.append(v)
    if not videos and code != 0:
        return [], "not_logged_in"
    return videos, None


def search_platforms(keywords, status=None):
    """用多组关键词在两个平台搜索。返回 (videos, platform_errors)。"""
    status = status or cli_status()
    videos, errors = [], {}
    for key, exe, source, argfn in (
        ("bilibili", "bili", "哔哩哔哩",
         lambda kw: ["search", kw, "--type", "video", "--max", "8", "--json"]),
        ("xiaohongshu", "xhs", "小红书",
         lambda kw: ["search", kw, "--type", "video", "--json"]),
    ):
        st = status.get(key, {})
        if not st.get("installed"):
            errors[key] = "not_installed"
            continue
        # 不用 status 的登录判断拦搜索：实测 status 可能误报未登录，
        # 但搜索本身能成功。直接试搜，失败时再报 not_logged_in。
        got_any = False
        for kw in keywords[:3]:
            found, err = _search_one(exe, argfn(kw), source)
            if err:
                errors[key] = err
                break
            videos.extend(found)
            got_any = True
        if got_any and key in errors and errors[key] == "bad_output":
            del errors[key]
    return videos, errors


def _duration_bucket(sec):
    if sec is None:
        return None
    if sec < 300:
        return "short"
    if sec <= 900:
        return "medium"
    return "long"


def _feedback_adjust(video, feedback):
    """根据老师之前的相符/不相符反馈调整分数。返回 (分差, 是否受影响)。"""
    if not feedback:
        return 0, False
    delta, influenced = 0, False
    for f in feedback:
        sign = 1 if f.get("verdict") == "good" else -1
        if f.get("url") and f["url"] == video["url"]:
            return (-100 if sign < 0 else 10), True  # 不相符的同一个视频直接沉底
        points = 0
        if f.get("author") and video.get("author") and f["author"] == video["author"]:
            points += 4
        if f.get("topic") and f["topic"] in video["title"]:
            points += 2
        if f.get("source") and f["source"] == video.get("source"):
            points += 1
        fb_bucket = _duration_bucket(f.get("duration_sec"))
        if fb_bucket and fb_bucket == _duration_bucket(video.get("duration_sec")):
            points += 1
        if points:
            delta += sign * points
            influenced = True
    return delta, influenced


def rank_videos(videos, plan, limit=12, feedback=None):
    """按相关性排序：标题含年级/主题词加分，时长合适加分，不适合小学生的词过滤。

    feedback 是该学生的历史反馈，会真实改变排序。
    返回 (排序后列表, 是否受反馈影响)。为兼容旧调用，无 feedback 时也返回元组。
    """
    grade = plan["grade"]
    topic = plan["topic"]
    weakness = plan["weakness"]
    seen, scored = set(), []
    any_influenced = [False]
    for v in videos:
        if v["url"] in seen:
            continue
        seen.add(v["url"])
        title = v["title"]
        if any(b in title for b in BAD_WORDS):
            continue
        score = 0
        if grade in title:
            score += 3
        if topic and topic in title:
            score += 3
        if weakness and weakness in title:
            score += 2
        for w in plan.get("level_words", []):
            if w in title:
                score += 1
                break
        d = v.get("duration_sec")
        if d is not None:
            if 120 <= d <= 1500:      # 2~25 分钟最合适
                score += 2
            elif d < 60 or d > 3600:  # 太短或太长
                score -= 2
        if v.get("plays", 0) >= 10000:
            score += 1
        delta, influenced = _feedback_adjust(v, feedback)
        score += delta
        if influenced:
            any_influenced[0] = True
        scored.append((score, v))
    scored.sort(key=lambda x: (-x[0], -x[1].get("plays", 0)))
    return [v for _, v in scored[:limit]], any_influenced[0]


# ---------------- 示例数据（仅供没登录时看界面长什么样） ----------------
def demo_videos(plan):
    grade, topic = plan["grade"], plan["topic"]
    samples = [
        ("一年级英语发音跟读", "哔哩哔哩", 480),
        ("自然拼读入门小课堂", "哔哩哔哩", 720),
        ("英语字母发音歌", "小红书", 300),
        ("小学生英语口语练习", "小红书", 600),
        ("拼音拼读趣味练习", "哔哩哔哩", 540),
        ("口算小达人训练", "小红书", 420),
    ]
    return [{"title": f"【示例】{t}", "url": "https://www.bilibili.com",
             "source": s, "duration_sec": d, "plays": 0, "author": "示例",
             "demo": True} for t, s, d in samples]
