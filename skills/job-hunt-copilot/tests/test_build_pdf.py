"""build_pdf 冒烟测试：能把一份最小 .tex 编成 PDF 并清理中间文件。

需要本机安装 XeLaTeX（latexmk 或 xelatex）。未安装时整组测试跳过，不算失败。
"""
import os
import shutil
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import build_pdf  # noqa: E402

HAS_XELATEX = bool(shutil.which("latexmk") or shutil.which("xelatex"))

# 最小可编译的 ctex 文档（含中文，验证中文字体回退链不报错）。
MINIMAL_TEX = r"""\documentclass[10pt,a4paper]{ctexart}
\usepackage[a4paper,margin=1cm]{geometry}
\begin{document}
\pagestyle{empty}
测试简历 Resume Test —— 项目介绍 $<$ 2\,s。
\end{document}
"""


@unittest.skipUnless(HAS_XELATEX, "未安装 XeLaTeX（latexmk/xelatex），跳过 PDF 编译测试")
class TestBuildPdf(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(self.work, ignore_errors=True))
        self.tex = os.path.join(self.work, "demo.tex")
        with open(self.tex, "w", encoding="utf-8") as fh:
            fh.write(MINIMAL_TEX)

    def test_compiles_to_pdf_and_cleans_aux(self):
        out = os.path.join(self.work, "demo.pdf")
        rc = build_pdf.compile_tex(self.tex, out)
        self.assertEqual(rc, 0, "编译应成功")
        self.assertTrue(os.path.isfile(out), "应生成 PDF")
        self.assertGreater(os.path.getsize(out), 0)
        # PDF 魔数
        with open(out, "rb") as fh:
            self.assertEqual(fh.read(5), b"%PDF-", "输出应为有效 PDF")
        # 中间文件应被清理
        for suf in (".aux", ".log", ".out"):
            self.assertFalse(
                os.path.isfile(os.path.join(self.work, "demo" + suf)),
                f"中间文件 demo{suf} 应被清理",
            )


class TestBuildPdfArgs(unittest.TestCase):
    """入参校验不依赖 XeLaTeX，始终运行。"""

    def test_rejects_non_tex(self):
        fd, path = tempfile.mkstemp(suffix=".md")
        os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        argv = sys.argv
        sys.argv = ["build_pdf.py", "--in", path]
        try:
            rc = build_pdf.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 2, "非 .tex 输入应返回 2")

    def test_missing_input(self):
        argv = sys.argv
        sys.argv = ["build_pdf.py", "--in", "no_such_file.tex"]
        try:
            rc = build_pdf.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
