# -*- coding: utf-8 -*-
"""本地测试：词典 / 收藏 / 适配器状态 / 示例模式。不联网、不登录。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dictionary
import favorites
import search_adapters


class TestDictionary(unittest.TestCase):
    def test_grade1_english_pronunciation(self):
        plan = dictionary.build_search_plan("一年级", "基础较弱", "英语发音很弱")
        self.assertEqual(plan["subject"], "英语")
        self.assertTrue(plan["matched"])
        self.assertTrue(any("一年级" in k for k in plan["keywords"]))
        self.assertTrue(any("发音" in k or "拼读" in k for k in plan["keywords"]))
        self.assertTrue(any(w in " ".join(plan["keywords"])
                            for w in ("入门", "基础", "慢慢讲")))

    def test_grade2_arithmetic(self):
        plan = dictionary.build_search_plan("二年级", "", "加减乘除很弱")
        self.assertEqual(plan["subject"], "数学")
        self.assertTrue(any("二年级" in k for k in plan["keywords"]))

    def test_kindergarten_language(self):
        plan = dictionary.build_search_plan("小班", "", "语言表达")
        self.assertTrue(plan["matched"])
        self.assertTrue(any("小班" in k or "幼儿" in k for k in plan["keywords"]))

    def test_grade6_fraction_word_problem(self):
        plan = dictionary.build_search_plan("六年级", "学得快", "分数应用题")
        self.assertEqual(plan["subject"], "数学")
        self.assertTrue(any("六年级" in k for k in plan["keywords"]))
        self.assertTrue(any(w in " ".join(plan["keywords"])
                            for w in ("进阶", "拓展", "提高", "挑战")))

    def test_vague_input(self):
        plan = dictionary.build_search_plan("三年级", "", "就是坐不住听不进去")
        self.assertTrue(plan["keywords"])  # 不崩，能给搜索词
        self.assertIn("专注力", plan["topic"] + plan["explanation"] + str(plan["keywords"])
                      + plan["topic"])

    def test_empty_input(self):
        plan = dictionary.build_search_plan("四年级", "", "")
        self.assertTrue(plan["keywords"])
        self.assertIn("薄弱点", plan["explanation"])

    def test_all_grades(self):
        for g in dictionary.GRADES:
            plan = dictionary.build_search_plan(g, "", "拼音")
            self.assertEqual(plan["grade"], g)
            self.assertLessEqual(len(plan["keywords"]), 5)

    def test_bad_grade_fallback(self):
        plan = dictionary.build_search_plan("大学", "", "拼音")
        self.assertIn(plan["grade"], dictionary.GRADES)


class TestFavorites(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(os.path.dirname(__file__), "_tmp_favorites.json")
        favorites.FAV_FILE = self.tmp
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def tearDown(self):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def test_add_categorize_sort_remove_persist(self):
        favorites.add_favorite("一年级英语发音跟读", "https://www.bilibili.com/video/BV1",
                               grade="一年级", subject="英语", topic="英语发音",
                               source="哔哩哔哩")
        favorites.add_favorite("二年级加减法", "https://www.bilibili.com/video/BV2",
                               grade="二年级", subject="数学", topic="加减法",
                               source="哔哩哔哩")
        favorites.add_favorite("自然拼读入门", "https://www.xiaohongshu.com/explore/abc",
                               grade="一年级", subject="英语", topic="英语发音",
                               source="小红书")
        # 重复收藏不重复存
        item, msg = favorites.add_favorite("重复", "https://www.bilibili.com/video/BV1")
        self.assertIsNotNone(msg)

        groups = favorites.list_favorites_grouped()
        self.assertEqual(len(groups), 2)
        self.assertTrue(groups[0]["category"].startswith("一年级"))  # 年级顺序
        self.assertEqual(len(groups[0]["items"]), 2)
        # 只存标题+链接类字段，没有视频文件字段
        for g in groups:
            for it in g["items"]:
                self.assertIn("title", it)
                self.assertIn("url", it)
                self.assertNotIn("video_file", it)

        # 持久化：重新读文件还在
        groups2 = favorites.list_favorites_grouped()
        self.assertEqual(sum(len(g["items"]) for g in groups2), 3)

        removed = favorites.remove_favorite("https://www.bilibili.com/video/BV2")
        self.assertEqual(removed, 1)
        groups3 = favorites.list_favorites_grouped()
        self.assertEqual(sum(len(g["items"]) for g in groups3), 2)


class TestAdapters(unittest.TestCase):
    def test_missing_cli_state(self):
        # 本机没装 bili/xhs 时，应报 not_installed 而不是崩或伪造
        status = {"bilibili": {"installed": False, "logged_in": False},
                  "xiaohongshu": {"installed": False, "logged_in": False}}
        videos, errors = search_adapters.search_platforms(["一年级 英语发音"], status)
        self.assertEqual(videos, [])
        self.assertEqual(errors["bilibili"], "not_installed")
        self.assertEqual(errors["xiaohongshu"], "not_installed")

    def test_not_logged_in_state(self):
        # status 可能误报未登录（实测），所以直接试搜；
        # 搜索返回认证错误时才报 not_logged_in
        status = {"bilibili": {"installed": True, "logged_in": False},
                  "xiaohongshu": {"installed": True, "logged_in": False}}
        orig_run = search_adapters._run
        search_adapters._run = lambda cmd, env_extra=None: (
            1, '{"ok": false, "error": {"code": "not_authenticated"}}', "")
        try:
            videos, errors = search_adapters.search_platforms(["一年级 英语发音"], status)
        finally:
            search_adapters._run = orig_run
        self.assertEqual(videos, [])
        self.assertEqual(errors["bilibili"], "not_logged_in")

    def test_demo_labelled(self):
        plan = dictionary.build_search_plan("一年级", "", "英语发音")
        demo = search_adapters.demo_videos(plan)
        self.assertTrue(demo)
        self.assertTrue(all(v.get("demo") for v in demo))
        self.assertTrue(all("示例" in v["title"] for v in demo))

    def test_rank_filters_and_dedupes(self):
        plan = dictionary.build_search_plan("一年级", "基础弱", "英语发音")
        videos = [
            {"title": "一年级英语发音跟读", "url": "https://a/1", "source": "哔哩哔哩",
             "duration_sec": 480, "plays": 50000, "author": ""},
            {"title": "一年级英语发音跟读", "url": "https://a/1", "source": "哔哩哔哩",
             "duration_sec": 480, "plays": 50000, "author": ""},
            {"title": "考研英语发音速成", "url": "https://a/2", "source": "哔哩哔哩",
             "duration_sec": 480, "plays": 99999, "author": ""},
        ]
        ranked, _ = search_adapters.rank_videos(videos, plan)
        self.assertEqual(len(ranked), 1)
        self.assertIn("一年级", ranked[0]["title"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


import profiles


class TestProfilesAndFeedback(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(os.path.dirname(__file__), "_tmp_students.json")
        profiles.STUDENTS_FILE = self.tmp
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def tearDown(self):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)

    def test_profile_accumulates(self):
        stu, _ = profiles.create_student("A小朋友", "一年级")
        sid = stu["id"]
        for grade, level, weak in [("一年级", "基础弱", "英语发音"),
                                   ("一年级", "基础弱", "英语发音跟读"),
                                   ("一年级", "", "拼音拼读"),
                                   ("二年级", "", "加减法")]:
            plan = dictionary.build_search_plan(grade, level, weak)
            profiles.record_search(sid, plan,
                [{"title": "示例视频", "url": "https://x/1", "source": "哔哩哔哩"}])
        stats = profiles.student_stats(sid)
        self.assertEqual(stats["search_count"], 4)
        subjects = {d["name"]: d["count"] for d in stats["subject_distribution"]}
        self.assertEqual(subjects.get("英语"), 2)
        self.assertEqual(subjects.get("语文"), 1)
        self.assertEqual(subjects.get("数学"), 1)
        self.assertEqual(len(stats["timeline"]), 4)
        self.assertIn("英语发音", stats["suggestion"])
        # 持久化：重新读文件还在
        stats2 = profiles.student_stats(sid)
        self.assertEqual(stats2["search_count"], 4)

    def test_feedback_changes_ranking(self):
        plan = dictionary.build_search_plan("一年级", "基础弱", "英语发音")
        videos = [
            {"title": "一年级英语发音跟读", "url": "https://a/1", "source": "哔哩哔哩",
             "duration_sec": 480, "plays": 50000, "author": "甲老师"},
            {"title": "一年级英语发音练习", "url": "https://a/2", "source": "哔哩哔哩",
             "duration_sec": 480, "plays": 50000, "author": "乙老师"},
        ]
        ranked0, influenced0 = search_adapters.rank_videos(list(videos), plan)
        self.assertFalse(influenced0)
        # 老师说乙老师的相符、甲老师的不相符
        feedback = [
            {"url": "https://a/2", "title": videos[1]["title"], "source": "哔哩哔哩",
             "author": "乙老师", "duration_sec": 480, "topic": "英语发音",
             "verdict": "good"},
            {"url": "https://a/1", "title": videos[0]["title"], "source": "哔哩哔哩",
             "author": "甲老师", "duration_sec": 480, "topic": "英语发音",
             "verdict": "bad"},
        ]
        ranked1, influenced1 = search_adapters.rank_videos(
            list(videos), plan, feedback=feedback)
        self.assertTrue(influenced1)
        self.assertEqual(ranked1[0]["author"], "乙老师")
        self.assertEqual(ranked1[-1]["author"], "甲老师")
        # 新视频同 UP主也会被带起来
        new_videos = [
            {"title": "一年级自然拼读", "url": "https://a/3", "source": "哔哩哔哩",
             "duration_sec": 500, "plays": 100, "author": "乙老师"},
            {"title": "一年级自然拼读", "url": "https://a/4", "source": "哔哩哔哩",
             "duration_sec": 500, "plays": 100, "author": "丙老师"},
        ]
        ranked2, _ = search_adapters.rank_videos(new_videos, plan, feedback=feedback)
        self.assertEqual(ranked2[0]["author"], "乙老师")


class TestNameResolutionAndDelete(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(os.path.dirname(__file__), "_tmp_students2.json")
        profiles.STUDENTS_FILE = self.tmp
        self.ftmp = os.path.join(os.path.dirname(__file__), "_tmp_favorites2.json")
        favorites.FAV_FILE = self.ftmp
        for p in (self.tmp, self.ftmp):
            if os.path.exists(p):
                os.remove(p)

    def tearDown(self):
        for p in (self.tmp, self.ftmp):
            if os.path.exists(p):
                os.remove(p)

    def test_no_name_no_record(self):
        stu, state = profiles.resolve_student("", "一年级")
        self.assertIsNone(stu)
        self.assertEqual(state, "no_name")
        self.assertEqual(profiles.list_students(), [])

    def test_surname_only_and_duplicate_prompt(self):
        stu, state = profiles.resolve_student("王", "一年级")
        self.assertEqual(state, "created")
        # 同姓氏再来：冲突，不默默合并
        stu2, state2 = profiles.resolve_student("王", "二年级")
        self.assertEqual(state2, "conflict")
        self.assertEqual(stu2["id"], stu["id"])
        self.assertEqual(len(profiles.list_students()), 1)
        # 老师确认就是这位：用已有档案
        stu3, state3 = profiles.resolve_student("王", "一年级", use_existing=True)
        self.assertEqual(state3, "existing")
        self.assertEqual(stu3["id"], stu["id"])
        # 加一个字：新档案，互不影响
        stu4, state4 = profiles.resolve_student("王小", "一年级")
        self.assertEqual(state4, "created")
        self.assertNotEqual(stu4["id"], stu["id"])
        self.assertEqual(len(profiles.list_students()), 2)

    def test_delete_archive(self):
        stu, _ = profiles.resolve_student("李", "三年级")
        plan = dictionary.build_search_plan("三年级", "", "作文")
        profiles.record_search(stu["id"], plan,
            [{"title": "作文课", "url": "https://x/9", "source": "哔哩哔哩"}])
        favorites.add_favorite("作文课", "https://x/9", grade="三年级",
                               subject="语文", topic="作文", source="哔哩哔哩",
                               student_id=stu["id"])
        self.assertEqual(profiles.delete_student(stu["id"]), 1)
        self.assertEqual(favorites.remove_by_student(stu["id"]), 1)
        self.assertIsNone(profiles.student_stats(stu["id"]))
        self.assertEqual(favorites.list_favorites_grouped(student_id=stu["id"]), [])
