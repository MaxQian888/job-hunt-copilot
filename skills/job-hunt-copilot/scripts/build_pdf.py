#!/usr/bin/env python3
"""把填好的 .tex（基于 resources/resume_template.tex）编译成单页 PDF。

为什么存在这个脚本：本 skill 的"符合要求"终版简历是 XeLaTeX 排版的单页 PDF（见 resume_template.tex）。
XeLaTeX 调用要跑两遍、要指定引擎、产出一堆 aux/log 中间文件、出错信息淹没在日志里。这个脚本把这些
固化下来：优先用 latexmk -xelatex（自动跑够轮数），没有就回退到跑两遍 xelatex，最后清理中间文件、
只把关键报错捞出来，并确认 PDF 真的生成。

模型只负责把 resume_template.tex 复制一份填好内容（LaTeX 转义见 references/project_intro_format.md），
再调用本脚本即可。

用法:
    python build_pdf.py --in resume_filled.tex --out resume.pdf
    python build_pdf.py --in resume_filled.tex            # --out 省略则与输入同名 .pdf

退出码: 0 成功; 2 入参错误; 3 缺 XeLaTeX; 4 编译失败。
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# 编译产生的中间文件后缀，成功后清理。.xdv 是 XeLaTeX 的中间格式，latexmk 会留下。
AUX_SUFFIXES = (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".synctex.gz", ".toc", ".xdv")


def _which(*names: str) -> str | None:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def _run(cmd: list[str], cwd: str) -> tuple[int, str]:
    proc = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return proc.returncode, (proc.stdout + "\n" + proc.stderr)


def _extract_errors(log: str, limit: int = 12) -> str:
    """从 TeX 日志里捞 ! 开头的报错行，给模型/用户一个能看懂的摘要。"""
    lines = [ln for ln in log.splitlines() if ln.startswith("!") or "Error" in ln]
    return "\n".join(lines[:limit]) if lines else log[-1500:]


def compile_tex(src: str, out_pdf: str) -> int:
    src = os.path.abspath(src)
    workdir = os.path.dirname(src)
    stem = os.path.splitext(os.path.basename(src))[0]

    latexmk = _which("latexmk")
    xelatex = _which("xelatex")
    if not latexmk and not xelatex:
        print(
            "[build_pdf] 未找到 XeLaTeX。请安装一个 TeX 发行版：\n"
            "  Windows: MiKTeX (https://miktex.org) 或 TeX Live\n"
            "  macOS:   MacTeX\n"
            "  Linux:   texlive-xetex + texlive-lang-chinese\n"
            "安装后确保 xelatex / latexmk 在 PATH 中。",
            file=sys.stderr,
        )
        return 3

    if latexmk:
        cmd = [latexmk, "-xelatex", "-interaction=nonstopmode", "-halt-on-error",
               f"-jobname={stem}", os.path.basename(src)]
        rc, log = _run(cmd, workdir)
    else:
        # 回退：跑两遍 xelatex 解决交叉引用/布局
        rc, log = 0, ""
        for _ in range(2):
            rc, log = _run(
                [xelatex, "-interaction=nonstopmode", "-halt-on-error", os.path.basename(src)],
                workdir,
            )
            if rc != 0:
                break

    produced = os.path.join(workdir, stem + ".pdf")
    if rc != 0 or not os.path.isfile(produced):
        print("[build_pdf] 编译失败。关键报错：\n" + _extract_errors(log), file=sys.stderr)
        return 4

    # 移动到目标路径
    out_pdf = os.path.abspath(out_pdf)
    if produced != out_pdf:
        os.makedirs(os.path.dirname(out_pdf) or ".", exist_ok=True)
        shutil.move(produced, out_pdf)

    # 清理中间文件
    for suf in AUX_SUFFIXES:
        aux = os.path.join(workdir, stem + suf)
        if os.path.isfile(aux):
            try:
                os.remove(aux)
            except OSError:
                pass

    size = os.path.getsize(out_pdf)
    print(f"[build_pdf] 已生成 {out_pdf} ({size} bytes)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="填好的 .tex → 单页 PDF（XeLaTeX）")
    ap.add_argument("--in", dest="src", required=True, help="输入 .tex 文件")
    ap.add_argument("--out", help="输出 .pdf 路径；省略则与输入同名")
    args = ap.parse_args()

    if not os.path.isfile(args.src):
        print(f"[build_pdf] 读不到输入文件: {args.src}", file=sys.stderr)
        return 2
    if not args.src.lower().endswith(".tex"):
        print(f"[build_pdf] 输入应为 .tex 文件: {args.src}", file=sys.stderr)
        return 2

    out_pdf = args.out or (os.path.splitext(args.src)[0] + ".pdf")
    return compile_tex(args.src, out_pdf)


if __name__ == "__main__":
    sys.exit(main())
