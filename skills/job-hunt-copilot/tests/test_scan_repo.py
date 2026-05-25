"""scan_repo 冒烟测试：建一个微型假仓，验证语言/依赖/README/结构检测。"""
import json
import os
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import scan_repo  # noqa: E402


class TestScanRepo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(self._cleanup)
        self._write("README.md", "# DemoApp\n一个用于测试的跨端应用。\n")
        self._write("package.json", json.dumps({
            "name": "demo",
            "dependencies": {"react": "^19", "next": "^16"},
            "devDependencies": {"typescript": "^5"},
        }))
        self._write("src/index.ts", "export const x = 1;\n")
        self._write("src/app.tsx", "export default function App() { return null; }\n")
        self._write("server/main.py", "print('hi')\n")
        # 应被跳过的目录
        self._write("node_modules/foo/index.js", "// junk\n")

    def _write(self, rel, content):
        full = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(content)

    def _cleanup(self):
        import shutil
        shutil.rmtree(self.repo, ignore_errors=True)

    def test_detects_languages_and_skips_node_modules(self):
        r = scan_repo.scan(self.repo, author=None)
        langs = {x["language"]: x["files"] for x in r["languages"]}
        self.assertEqual(langs.get("TypeScript"), 2, "应数到 2 个 ts/tsx，且 node_modules 被跳过")
        self.assertEqual(langs.get("Python"), 1)
        self.assertNotIn("JavaScript", langs, "node_modules 里的 .js 不应计入")

    def test_extracts_dependencies(self):
        r = scan_repo.scan(self.repo, author=None)
        self.assertIn("package.json", r["manifests"])
        deps = r["dependencies"]["package.json"]
        for pkg in ("react", "next", "typescript"):
            self.assertIn(pkg, deps)

    def test_readme_excerpt_and_top_level(self):
        r = scan_repo.scan(self.repo, author=None)
        self.assertIn("DemoApp", r["readme_excerpt"])
        self.assertIn("src/", r["top_level"])
        self.assertNotIn("node_modules/", r["top_level"])

    def test_non_git_repo_has_empty_git(self):
        r = scan_repo.scan(self.repo, author=None)
        self.assertEqual(r["git"], {}, "非 git 仓库 git 字段应为空")

    def test_missing_path_returns_error(self):
        argv = sys.argv
        sys.argv = ["scan_repo.py", "--path", os.path.join(self.repo, "does_not_exist")]
        try:
            rc = scan_repo.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 2, "不存在的路径应返回退出码 2")


if __name__ == "__main__":
    unittest.main()
