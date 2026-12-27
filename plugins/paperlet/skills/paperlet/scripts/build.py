#!/usr/bin/env python3
"""日本語の LaTeX 文書を、シェルエスケープ無しで PDF にする。"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

FLAGS = ["-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "-no-shell-escape"]
AUXILIARY = {".aux", ".toc", ".lof", ".lot", ".out", ".bbl"}
MAX_PASSES = 6


def error(message):
    print(message, file=sys.stderr)


def missing_resource(source):
    """原稿が必要とする日本語用のファイルのうち、TeX に無いものを返す。"""
    kpsewhich = shutil.which("kpsewhich")
    text = source.read_text(encoding="utf-8-sig", errors="replace")
    if not kpsewhich or not ("ltjsarticle" in text or "paperlet" in text):
        return None
    for name in ("ltjsarticle.cls", "luatexja-fontspec.sty"):
        probe = subprocess.run([kpsewhich, "-progname=lualatex", name],
                               cwd=source.parent, capture_output=True, text=True)
        if probe.returncode or not probe.stdout.strip():
            return name
    return None


def auxiliary_files(folder):
    """組版の結果に影響する補助ファイルの内容を返す。変化しなければ、組版は収束している。"""
    return {path: path.read_bytes() for path in folder.rglob("*")
            if path.suffix in AUXILIARY and path.is_file()}


def bibliography_command(source):
    """1 回目の処理の結果から、文献処理のコマンドを決める。不要なら None。"""
    aux = b"".join(data for path, data in auxiliary_files(source.parent).items()
                   if path.suffix == ".aux")
    if b"\\bibdata" in aux:
        return ["bibtex", source.stem]
    if b"\\abx@aux@" in aux:  # biblatex
        return ["biber", source.stem]
    return None


def typeset(source, run):
    """補助ファイルが変化しなくなるまで、LuaLaTeX を繰り返す。"""
    latex = ["lualatex", *FLAGS, source.name]
    if not run(latex):
        return False
    bibliography = bibliography_command(source)
    if bibliography and not run(bibliography):
        return False
    for _ in range(MAX_PASSES - 1):
        before = auxiliary_files(source.parent)
        if not run(latex):
            return False
        if auxiliary_files(source.parent) == before:
            return True
    error(f"{MAX_PASSES} 回処理しても、相互参照や目次が安定しません。")
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="主となる .tex ファイル")
    args = parser.parse_args()
    source = args.source.resolve()
    if not source.is_file() or source.suffix.lower() != ".tex":
        parser.error("既存の .tex ファイルを指定してください")
    if not shutil.which("lualatex"):
        error("lualatex がありません。LuaTeX-ja を含む TeX Live などを導入してください。")
        return 2
    missing = missing_resource(source)
    if missing:
        error(f"{missing} がありません。LuaTeX-ja を導入してください"
              "（TeX Live の collection-langjapanese、Debian/Ubuntu の texlive-lang-japanese）。")
        return 2

    # ログの折り返しを抑え、validate.py が警告を 1 行で読めるようにする。
    env = {**os.environ, "max_print_line": "1000"}

    def run(command):
        if not shutil.which(command[0]):
            error(f"{command[0]} がありません。")
            return False
        code = subprocess.run(command, cwd=source.parent, env=env).returncode
        if code:
            error(f"{command[0]} が失敗しました（終了コード {code}）。既存の PDF は古い可能性があります。")
        return code == 0

    if not typeset(source, run):
        return 1
    pdf = source.with_suffix(".pdf")
    if not pdf.is_file() or pdf.stat().st_size == 0:
        error("処理は終了しましたが、PDF が作成されていません。")
        return 1
    print(f"作成: {pdf}")
    print("validate.py で検査し、全ページを目視で確認してください。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
