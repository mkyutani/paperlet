"""ひな型を実際に組版し、書体などの指定が PDF に反映されることを確かめる。

実行: python3 -m unittest discover -s tests
LuaTeX-ja と Poppler が必要。書体は LuaTeX-ja が使用する原ノ味と、Latin Modern だけを使う。
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "paperlet"
SKILL = PLUGIN / "skills" / "paperlet"

BIB = "@article{a, author={Knuth, D.}, title={Literate Programming}, journal={J}, year={1984}}\n"
CITE = "\\cite{a}\\bibliographystyle{plain}\\bibliography{refs}\n\\end{document}"

# 名前: (クラスオプション, \paperletsetup の内容, \end{document} の置換)
CASES = {
    "default": ("a4paper,11pt,titlepage", "", None),
    "fonts": ("a4paper,10pt",
              "ja-main-font={HaranoAjiGothic-Medium.otf},"
              "ja-main-font-options={BoldFont={HaranoAjiGothic-Heavy.otf}},"
              "main-font={lmsans10-regular.otf}, heading=mincho,"
              "line-spread=1.4, geometry={top=40mm,left=35mm}", None),
    "b5": ("b5paper,10pt,landscape", "", None),
    "missing": ("a4paper,11pt", "ja-main-font={No Such Font}", None),
    "unknown": ("a4paper,11pt", "no-such-key=1", None),
    "bib": ("a4paper,11pt", "", CITE),
}


def script(name, *args):
    return subprocess.run([sys.executable, str(SKILL / "scripts" / name), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def errors(output):
    """TeX の出力から、エラーの行（-file-line-error の形式）だけを抜き出す。"""
    return "\n".join(re.findall(r"^\S+\.\w+:\d+: .*$", output, re.M)) + "\n"


def build(base, name):
    options, setup, ending = CASES[name]
    work = base / name
    work.mkdir()
    shutil.copy(SKILL / "assets" / "paperlet.sty", work)
    (work / "refs.bib").write_text(BIB, encoding="utf-8")
    text = (SKILL / "assets" / "main.tex").read_text(encoding="utf-8")
    text = text.replace("a4paper,11pt,titlepage", options)
    text = text.replace("\\title{", "\\paperletsetup{" + setup + "}\n\\title{", 1)
    if ending:
        text = text.replace("\\end{document}", ending)
    (work / "main.tex").write_text(text, encoding="utf-8")
    return script("build.py", work / "main.tex")


class PaperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)
        # 最初の 1 件で書体のキャッシュを作成してから、残りを並列に処理する。
        first, *rest = CASES
        cls.results = {first: build(cls.base, first)}
        with ThreadPoolExecutor() as pool:
            cls.results.update(zip(rest, pool.map(lambda n: build(cls.base, n), rest)))

    def check(self, name, *args):
        result = self.results[name]
        self.assertEqual(result.returncode, 0, errors(result.stdout) + result.stderr)
        report = script("validate.py", self.base / name / "main.pdf", *args)
        self.assertEqual(report.returncode, 0, report.stdout + report.stderr)
        return report.stdout

    def test_default(self):
        self.check("default")

    def test_fonts(self):
        out = self.check("fonts")
        self.assertIn("HaranoAjiGothic-Medium", out)
        self.assertIn("HaranoAjiGothic-Heavy", out)
        self.assertIn("LMSans10-Regular", out)

    def test_b5_is_jis_and_landscape(self):
        self.check("b5", "--allow-other-size")
        self.assertEqual(script("validate.py", self.base / "b5" / "main.pdf").returncode, 1)
        info = subprocess.run(["pdfinfo", str(self.base / "b5" / "main.pdf")],
                              capture_output=True, text=True).stdout
        width, height = map(float, re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info).groups())
        self.assertAlmostEqual(width, 257 / 25.4 * 72, delta=1)
        self.assertAlmostEqual(height, 182 / 25.4 * 72, delta=1)

    def test_missing_font_is_an_error(self):
        self.assertEqual(self.results["missing"].returncode, 1)
        self.assertIn("Font 'No Such Font' not found", errors(self.results["missing"].stdout))

    def test_unknown_key_is_an_error(self):
        self.assertEqual(self.results["unknown"].returncode, 1)
        self.assertIn("no-such-key", errors(self.results["unknown"].stdout))

    def test_bibliography(self):
        self.check("bib")
        self.assertIn("Knuth", (self.base / "bib" / "main.bbl").read_text(encoding="utf-8"))


class ManifestTest(unittest.TestCase):
    def test_manifests_agree(self):
        portable = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        portable.pop("$schema")
        self.assertEqual(portable, claude)
        style = (SKILL / "assets" / "paperlet.sty").read_text(encoding="utf-8")
        self.assertIn(f"v{claude['version']} ", style)


if __name__ == "__main__":
    unittest.main()
