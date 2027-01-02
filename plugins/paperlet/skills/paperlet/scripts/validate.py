#!/usr/bin/env python3
"""文書の PDF と TeX のログを検査する。全ページの目視確認は別に必要。"""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys

A4 = (595.28, 841.89)
LOG_PATTERNS = re.compile(
    r"^! |(?:Citation|Reference).*undefined|undefined (?:references|citations)|"
    r"Rerun to get cross-references right|Missing character:|"
    r"Overfull \\[hv]box|Package .* Error:|LaTeX Error:|"
    r"Label\(s\) may have changed|Unused global option|"
    r"means the papersize in the ISO B", re.I)


def run(*command):
    return subprocess.run(command, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--log", type=Path, help="TeX のログ（既定: PDF と同名の .log）")
    parser.add_argument("--allow-other-size", action="store_true",
                        help="A4 縦以外の用紙を指定した文書で使う")
    args = parser.parse_args()
    pdf = args.pdf.resolve()
    if not pdf.is_file() or pdf.stat().st_size == 0:
        print("PDF が無いか、空です。", file=sys.stderr)
        return 2
    if not all(map(shutil.which, ("pdfinfo", "pdftotext", "pdffonts"))):
        print("Poppler（pdfinfo・pdftotext・pdffonts）がありません。同等の検査を別の方法で行ってください。",
              file=sys.stderr)
        return 2
    info = run("pdfinfo", str(pdf))
    if info.returncode:
        print(info.stderr, file=sys.stderr)
        return 2
    issues = []
    pages = re.search(r"^Pages:\s+(\d+)", info.stdout, re.M)
    size = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+)", info.stdout, re.M)
    if not pages or int(pages.group(1)) < 1:
        issues.append("ページ数を読み取れません。")
    else:
        print(f"ページ数: {pages.group(1)}")
    if not args.allow_other_size:
        if not size or any(abs(float(got) - want) > 2 for got, want in zip(size.groups(), A4)):
            issues.append("1 ページ目が A4 縦ではありません。指定された用紙を確認してください。")

    fonts = run("pdffonts", str(pdf))
    if fonts.returncode:
        issues.append(f"書体の情報を取得できません: {fonts.stderr.strip()}")
    else:
        # 列: name type encoding emb sub uni object-ID（type と encoding は空白を含む）
        rows = [line.split() for line in fonts.stdout.splitlines()[2:] if line.strip()]
        names = sorted({re.sub(r"^[A-Z]{6}\+", "", row[0]) for row in rows})
        print(f"書体: {', '.join(names)}")
        for row in rows:
            if row[-5] != "yes":
                issues.append(f"書体が埋め込まれていません: {row[0]}")

    extraction = run("pdftotext", "-enc", "UTF-8", "-layout", str(pdf), "-")
    if extraction.returncode:
        issues.append(f"文字の抽出に失敗しました: {extraction.stderr.strip()}")
    else:
        content = extraction.stdout
        if not content.strip():
            issues.append("抽出した文字が空です。")
        if "\ufffd" in content:
            issues.append("抽出した文字に置換文字（U+FFFD）があります。字形を確認してください。")
        if re.search(r"\*\*[^*\n]+\*\*|```", content):
            issues.append("Markdown の強調またはコードの記号が残っている可能性があります。")
        count = len(re.sub(r"\s+", "", content))
        print(f"空白以外の文字数（目次・文献・ページ番号などを含む）: {count}")

    log = args.log or pdf.with_suffix(".log")
    if not log.is_file():
        issues.append("TeX のログがありません。処理時の出力を別に確認してください。")
    else:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if LOG_PATTERNS.search(line):
                issues.append(f"TeX のログ: {line.strip()}")
    if issues:
        print("次の点を確認または修正してください:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("自動検査は合格です。全ページを画像にして目視で確認し、本文と出典を照合してください。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
