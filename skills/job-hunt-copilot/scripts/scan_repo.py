#!/usr/bin/env python3
"""扫描一个本地代码仓库，输出可用于写简历项目介绍的**确定性事实**。

为什么存在这个脚本：模块十要"分析指定项目→写项目介绍"。如果让模型自由读代码再凭印象
总结技术栈和规模，容易把"看起来用了"写成"用了"、把没有的数字编出来。这个脚本只报**能从
文件系统/依赖清单/git 确定下来的事实**：检测到哪些语言、各多少文件、依赖清单里声明了什么、
README 头部写了什么、git 提交数与时间跨度、顶层目录结构。

模型据此写 bullet 时，技术栈只能从这里检测到的依赖/语言里取；规模类数字（文件数、提交数）
可直接用；**成果类指标（性能、转化等）本脚本不产出**——那必须来自 README 或用户确认。

用法:
    python scan_repo.py --path <repo_dir> [--author <git作者过滤>] [--json]

退出码: 0 成功; 2 路径不存在/不是目录。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# 扩展名 → 语言。只列简历里值得提的主流语言，杂项归到"其他"。
EXT_LANG = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".py": "Python", ".rs": "Rust", ".go": "Go", ".java": "Java", ".kt": "Kotlin",
    ".swift": "Swift", ".c": "C", ".h": "C/C++ 头文件", ".hpp": "C++", ".cc": "C++",
    ".cpp": "C++", ".cxx": "C++", ".cs": "C#", ".rb": "Ruby", ".php": "PHP",
    ".scala": "Scala", ".dart": "Dart", ".lua": "Lua", ".sh": "Shell",
    ".vue": "Vue", ".svelte": "Svelte", ".sql": "SQL",
}
# 这些目录不计入扫描（依赖、构建产物、版本库内部）。
SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", "out", "target", "__pycache__",
    ".venv", "venv", ".next", ".turbo", "vendor", ".idea", ".vscode",
    "coverage", ".pytest_cache", ".mypy_cache", "Pods",
}
# 依赖清单文件 → 用什么解析器抽依赖名。
MANIFESTS = [
    "package.json", "Cargo.toml", "pyproject.toml", "requirements.txt",
    "go.mod", "CMakeLists.txt", "xmake.lua", "pom.xml", "build.gradle",
    "Gemfile", "composer.json", "pubspec.yaml",
]


def _walk(path: str):
    """遍历仓库文件，跳过 SKIP_DIRS。"""
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield os.path.join(root, f)


def detect_languages(path: str) -> list[dict]:
    counter: Counter = Counter()
    for fp in _walk(path):
        ext = os.path.splitext(fp)[1].lower()
        lang = EXT_LANG.get(ext)
        if lang:
            counter[lang] += 1
    return [{"language": l, "files": n} for l, n in counter.most_common()]


def detect_manifests(path: str) -> list[str]:
    """返回仓库里存在的依赖清单（相对路径），只看根与一级子目录，避免深扫 monorepo 噪声。"""
    found = []
    for name in MANIFESTS:
        if os.path.isfile(os.path.join(path, name)):
            found.append(name)
    # 一级子目录（monorepo 常见 packages/*）
    try:
        for entry in os.listdir(path):
            sub = os.path.join(path, entry)
            if os.path.isdir(sub) and entry not in SKIP_DIRS:
                for name in MANIFESTS:
                    if os.path.isfile(os.path.join(sub, name)):
                        found.append(f"{entry}/{name}")
    except OSError:
        pass
    return found


def extract_dependencies(path: str) -> dict:
    """从根 package.json / Cargo.toml / pyproject.toml 抽声明的依赖名（仅名字，不猜版本含义）。"""
    deps: dict[str, list[str]] = {}

    pkg = os.path.join(path, "package.json")
    if os.path.isfile(pkg):
        try:
            with open(pkg, encoding="utf-8") as fh:
                data = json.load(fh)
            names = sorted(set(data.get("dependencies", {})) | set(data.get("devDependencies", {})))
            if names:
                deps["package.json"] = names
        except (OSError, json.JSONDecodeError):
            pass

    cargo = os.path.join(path, "Cargo.toml")
    if os.path.isfile(cargo):
        names = _toml_section_keys(cargo, "dependencies")
        if names:
            deps["Cargo.toml"] = names

    pyproj = os.path.join(path, "pyproject.toml")
    if os.path.isfile(pyproj):
        names = _pyproject_deps(pyproj)
        if names:
            deps["pyproject.toml"] = names

    return deps


def _toml_section_keys(path: str, section: str) -> list[str]:
    """极简 TOML：抓 [section] 下的 key（不引入 toml 依赖，够用即可）。"""
    keys: list[str] = []
    in_section = False
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if s.startswith("[") and s.endswith("]"):
                    in_section = s.strip("[]") == section
                    continue
                if in_section and "=" in s and not s.startswith("#"):
                    keys.append(s.split("=")[0].strip().strip('"'))
    except OSError:
        return []
    return [k for k in keys if k]


def _pyproject_deps(path: str) -> list[str]:
    """从 pyproject 抓 [project] dependencies = [...] 里的包名。"""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    m = re.search(r"dependencies\s*=\s*\[(.*?)\]", text, re.S)
    if not m:
        return []
    names = re.findall(r'["\']([A-Za-z0-9_.\-]+)', m.group(1))
    return sorted(set(names))


def read_readme(path: str, max_chars: int = 1200) -> str:
    for name in ("README.md", "readme.md", "README.rst", "README.txt", "README"):
        fp = os.path.join(path, name)
        if os.path.isfile(fp):
            try:
                with open(fp, encoding="utf-8") as fh:
                    text = fh.read().strip()
                return text[:max_chars]
            except OSError:
                continue
    return ""


def git_stats(path: str, author: str | None) -> dict:
    """git 提交数 + 时间跨度（可按作者过滤）。非 git 仓库返回空。"""
    if not os.path.isdir(os.path.join(path, ".git")):
        return {}

    def _git(args: list[str]) -> str:
        try:
            return subprocess.run(
                ["git", "-C", path] + args,
                capture_output=True, text=True, encoding="utf-8", timeout=20,
            ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    log_args = ["log", "--pretty=%ad", "--date=short"]
    if author:
        log_args += [f"--author={author}"]
    dates = [d for d in _git(log_args).splitlines() if d]
    stats = {"commits": len(dates)}
    if dates:
        stats["first_commit"] = dates[-1]
        stats["last_commit"] = dates[0]
    if author:
        stats["author_filter"] = author
    return stats


def top_tree(path: str, max_entries: int = 25) -> list[str]:
    """顶层目录/文件名（跳过 SKIP_DIRS），帮模型理解仓库结构。"""
    out = []
    try:
        for entry in sorted(os.listdir(path)):
            if entry in SKIP_DIRS:
                continue
            full = os.path.join(path, entry)
            out.append(entry + ("/" if os.path.isdir(full) else ""))
    except OSError:
        return []
    return out[:max_entries]


def scan(path: str, author: str | None) -> dict:
    return {
        "repo": os.path.basename(os.path.abspath(path)),
        "languages": detect_languages(path),
        "manifests": detect_manifests(path),
        "dependencies": extract_dependencies(path),
        "git": git_stats(path, author),
        "top_level": top_tree(path),
        "readme_excerpt": read_readme(path),
    }


def render_human(r: dict) -> str:
    out = [f"## 仓库扫描事实：{r['repo']}\n"]
    out.append("> 以下是**确定性事实**。技术栈只能从这里取；成果类指标（性能/转化）须另从 README 或用户确认。\n")

    out.append("### 语言（按文件数）")
    if r["languages"]:
        out.append("、".join(f"{x['language']}({x['files']})" for x in r["languages"]))
    else:
        out.append("_未检测到主流语言源文件_")
    out.append("")

    out.append("### 依赖清单")
    out.append("、".join(r["manifests"]) if r["manifests"] else "_未发现依赖清单_")
    out.append("")

    if r["dependencies"]:
        out.append("### 声明的依赖（节选，写技术栈只能从这里取）")
        for mf, names in r["dependencies"].items():
            shown = "、".join(names[:40])
            more = f" …(共 {len(names)} 个)" if len(names) > 40 else ""
            out.append(f"- **{mf}**：{shown}{more}")
        out.append("")

    if r["git"]:
        g = r["git"]
        span = f"{g.get('first_commit','?')} → {g.get('last_commit','?')}"
        af = f"（作者过滤：{g['author_filter']}）" if g.get("author_filter") else ""
        out.append(f"### Git：{g['commits']} 次提交{af}，时间跨度 {span}")
        out.append("")

    out.append("### 顶层结构")
    out.append("、".join(r["top_level"]) if r["top_level"] else "_空_")
    out.append("")

    if r["readme_excerpt"]:
        out.append("### README 摘录（前 1200 字）")
        out.append("```\n" + r["readme_excerpt"] + "\n```")
    out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="扫描本地仓库，输出写简历项目介绍所需的确定性事实")
    ap.add_argument("--path", required=True, help="本地仓库目录")
    ap.add_argument("--author", help="git 作者过滤（只统计你本人的提交，可用姓名或邮箱片段）")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非人类可读文本")
    args = ap.parse_args()

    if not os.path.isdir(args.path):
        print(f"[scan_repo] 路径不存在或不是目录: {args.path}", file=sys.stderr)
        return 2

    result = scan(args.path, args.author)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_human(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
