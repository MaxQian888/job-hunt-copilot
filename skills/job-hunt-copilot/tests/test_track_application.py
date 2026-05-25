"""track_application 冒烟测试：投递记录 add/update + 看板渲染。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import track_application as ta  # noqa: E402


def add_args(company, role, **kw):
    base = dict(company=company, role=role, status=None, resume=None,
                jd_link=None, next=None, notes=None, date=None)
    base.update(kw)
    return SimpleNamespace(**base)


def update_args(**kw):
    base = dict(id=None, match=None, status=None, resume=None,
                jd_link=None, next=None, notes=None)
    base.update(kw)
    return SimpleNamespace(**base)


class TestTrackApplication(unittest.TestCase):
    def test_add_then_update_and_board(self):
        items = []
        rc = ta.cmd_add(add_args("字节跳动", "AI产品经理", status="已投",
                                  resume="resume_pm.docx"), items)
        self.assertEqual(rc, 0)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], 1)
        self.assertEqual(items[0]["status"], "已投")

        # 更新状态
        rc = ta.cmd_update(update_args(id=1, status="一面", next="周四技术面"), items)
        self.assertEqual(rc, 0)
        self.assertEqual(items[0]["status"], "一面")
        self.assertEqual(items[0]["next_step"], "周四技术面")

        # 看板包含公司名与状态分组
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ta.cmd_board(SimpleNamespace(), items)
        out = buf.getvalue()
        self.assertIn("字节跳动", out)
        self.assertIn("一面", out)
        self.assertIn("求职看板", out)

    def test_duplicate_add_rejected(self):
        items = []
        ta.cmd_add(add_args("腾讯", "后端开发"), items)
        rc = ta.cmd_add(add_args("腾讯", "后端开发"), items)
        self.assertEqual(rc, 2, "同公司同岗位重复 add 应被拒")
        self.assertEqual(len(items), 1)

    def test_update_no_match_returns_error(self):
        items = []
        ta.cmd_add(add_args("阿里", "前端"), items)
        rc = ta.cmd_update(update_args(match="不存在的公司", status="Offer"), items)
        self.assertEqual(rc, 2)

    def test_save_load_roundtrip(self):
        fd, store = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        self.addCleanup(lambda: os.path.exists(store) and os.remove(store))
        items = []
        ta.cmd_add(add_args("美团", "数据工程"), items)
        ta._save(store, items)
        loaded = ta._load(store)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["company"], "美团")

    def test_empty_board(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ta.cmd_board(SimpleNamespace(), [])
        self.assertIn("暂无投递记录", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
