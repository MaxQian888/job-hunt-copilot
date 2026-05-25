"""build_docx.render() 冒烟测试：Markdown 子集能渲染成有效的 .docx。"""
import os
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import build_docx  # noqa: E402

SAMPLE_MD = """\
# 张三

## 个人简介
资深前端工程师，**5 年**经验。

## 项目经历
- 主导 *组件库* 重构，首屏时间下降 40%
- 推动 `Vite` 迁移，构建提速 3 倍

---

## 技能
1. React / TypeScript
2. 性能优化

> 备注：可量化结果优先。
"""


class TestBuildDocx(unittest.TestCase):
    def _render_to_file(self, style="resume"):
        doc = build_docx.render(SAMPLE_MD, style)
        fd, path = tempfile.mkstemp(suffix=".docx")
        os.close(fd)
        doc.save(path)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        return path

    def test_renders_nonempty_valid_docx(self):
        path = self._render_to_file()
        self.assertTrue(os.path.exists(path))
        self.assertGreater(os.path.getsize(path), 0, "生成的 docx 不应为空")
        # .docx 本质是 zip，必须含 word/document.xml 才是有效文档
        self.assertTrue(zipfile.is_zipfile(path), "输出应为有效的 zip/docx")
        with zipfile.ZipFile(path) as zf:
            self.assertIn("word/document.xml", zf.namelist())

    def test_content_text_present(self):
        path = self._render_to_file()
        with zipfile.ZipFile(path) as zf:
            xml = zf.read("word/document.xml").decode("utf-8")
        # 标题、bullet、有序列表、引用里的文本都应出现在文档体里
        for token in ["张三", "组件库", "React", "可量化结果优先"]:
            self.assertIn(token, xml, f"文档应包含「{token}」")

    def test_all_styles_render(self):
        for style in ("resume", "letter", "pitch"):
            path = self._render_to_file(style)
            self.assertTrue(zipfile.is_zipfile(path), f"style={style} 应产出有效 docx")


if __name__ == "__main__":
    unittest.main()
