"""analyze_jd_match 冒烟测试：JD ↔ 项目库匹配的覆盖/缺口/排序符合预期。"""
import os
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import analyze_jd_match as ajm  # noqa: E402

PROJ_FRONTEND = """\
# 组件库重构

## 背景与问题
旧组件库难维护。

## 结果与数据
首屏时间下降，复用率提升。React TypeScript 性能优化。

## 能力标签
- React
- 性能优化
- 组件化
"""

PROJ_BACKEND = """\
# 订单系统重构

## 背景与问题
高并发下单超时。

## 结果与数据
QPS 提升，P99 延迟下降。分布式 微服务 缓存。

## 能力标签
- 高并发
- 分布式
- 微服务
"""


class TestAnalyzeJdMatch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(self._cleanup)
        for name, content in (("frontend.md", PROJ_FRONTEND), ("backend.md", PROJ_BACKEND)):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as fh:
                fh.write(content)

    def _cleanup(self):
        for f in os.listdir(self.tmp):
            os.remove(os.path.join(self.tmp, f))
        os.rmdir(self.tmp)

    def test_load_projects_skips_example(self):
        with open(os.path.join(self.tmp, "示例项目_可删除.md"), "w", encoding="utf-8") as fh:
            fh.write("# 示例\n## 能力标签\n- foo\n")
        names = {p["name"] for p in ajm.load_projects(self.tmp)}
        self.assertIn("frontend", names)
        self.assertNotIn("示例项目_可删除", names, "示例/可删除项目应被跳过")

    def test_frontend_jd_ranks_frontend_project_first(self):
        projects = ajm.load_projects(self.tmp)
        result = ajm.analyze("React 前端 性能优化 组件化 TypeScript", projects)
        self.assertEqual(result["project_ranking"][0]["project"], "frontend")
        # 排序按 score 降序
        scores = [r["score"] for r in result["project_ranking"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_covered_and_gaps(self):
        projects = ajm.load_projects(self.tmp)
        # kubernetes 在两个项目里都没有 → 应进 gaps；react 在前端项目里 → 应进 covered
        result = ajm.analyze("React kubernetes 性能优化", projects)
        covered_l = {c.lower() for c in result["covered"]}
        gaps_l = {g.lower() for g in result["gaps"]}
        self.assertIn("react", covered_l)
        self.assertIn("kubernetes", gaps_l)
        self.assertNotIn("react", gaps_l)

    def test_match_score_in_range(self):
        projects = ajm.load_projects(self.tmp)
        result = ajm.analyze("React 高并发 分布式", projects)
        self.assertGreaterEqual(result["match_score"], 0)
        self.assertLessEqual(result["match_score"], 100)


if __name__ == "__main__":
    unittest.main()
