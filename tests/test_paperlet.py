"""ひな型を実際に組版し、書体などの指定が PDF に反映されることを確かめる。

実行: python3 -m unittest discover -s tests
LuaTeX-ja と Poppler が必要。書体は原ノ味と Latin Modern があればよい。
既定の BIZ UDP の確認は、インストールされている環境だけで行う。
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

BOLD = "本文の\\textbf{太字}\n\\end{document}"

HARANO = ("ja-main-font={HaranoAjiMincho-Regular.otf},"
          "ja-main-font-options={BoldFont={HaranoAjiMincho-Bold.otf}},"
          "ja-sans-font={HaranoAjiGothic-Medium.otf},")

# 名前: (クラスオプション, \paperletsetup の内容, \end{document} の置換)
CASES = {
    "default": ("paper=a4paper,11pt,titlepage", "", BOLD),
    "fallback": ("paper=a4paper,11pt", "", BOLD),
    "fonts": ("paper=a4paper,10pt",
              "ja-main-font={HaranoAjiGothic-Medium.otf},"
              "ja-main-font-options={BoldFont={HaranoAjiGothic-Heavy.otf}},"
              "main-font={lmsans10-regular.otf}, heading=mincho,"
              "line-spread=1.4, geometry={top=40mm,left=35mm}", None),
    "b5": ("paper=b5j,10pt,landscape", "", None),
    "b5-geometry": ("paper=b5j,10pt,landscape", "geometry={left=30mm,right=30mm}",
                    "\\typeout{WIDTH=\\the\\textwidth}\n\\end{document}"),
    "mincho": ("paper=a4paper,11pt", HARANO + "heading=mincho", None),
    "report": ("paper=a4paper,11pt,report", HARANO + "heading=mincho",
               "\\part{部}\\chapter{章}\\section{節}\n\\end{document}"),
    "path": ("paper=a4paper,11pt",
             "ja-main-font={My-Regular.otf},"
             "ja-main-font-options={Path=./fonts/, BoldFont=My-Bold.otf},"
             "ja-sans-font={My}, ja-sans-font-options={Path=./fonts/, Extension=.otf,"
             "UprightFont=*-Regular, BoldFont=*-Bold}", BOLD),
    "path-missing": ("paper=a4paper,11pt",
                     "ja-main-font={None.otf}, ja-main-font-options={Path=./fonts/}", None),
    "iso-b5": ("b5paper,10pt", "", None),
    "missing": ("paper=a4paper,11pt", "ja-main-font={No Such Font}", None),
    "unknown": ("paper=a4paper,11pt", "no-such-key=1", None),
    "bib": ("paper=a4paper,11pt", "", CITE),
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
    if name == "fallback":  # BIZ UDP が無い環境を再現する
        style = work / "paperlet.sty"
        style.write_text(style.read_text(encoding="utf-8").replace("{BIZ UDP", "{No Such "),
                         encoding="utf-8")
    if name.startswith("path"):
        (work / "fonts").mkdir()
        for weight in ("Regular", "Bold"):
            found = subprocess.run(["kpsewhich", f"HaranoAjiMincho-{weight}.otf"],
                                   capture_output=True, text=True, check=True).stdout.strip()
            shutil.copy(found, work / "fonts" / f"My-{weight}.otf")
    (work / "refs.bib").write_text(BIB, encoding="utf-8")
    text = (SKILL / "assets" / "main.tex").read_text(encoding="utf-8")
    text = text.replace("paper=a4paper,11pt,titlepage", options)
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
        out = self.check("default")
        fonts = shutil.which("fc-list") and subprocess.run(
            ["fc-list", ":", "family"], capture_output=True, text=True).stdout
        if not fonts or "BIZ UDPMincho" not in fonts or "BIZ UDPGothic" not in fonts:
            self.skipTest("BIZ UDP がインストールされていない")
        self.assertIn("BIZUDPMincho-Regular", out)
        self.assertIn("BIZUDPGothic-Bold", out)
        self.assertNotIn("BIZUDPGothic-Regular", out)

    def test_fallback_without_biz_udp(self):
        out = self.check("fallback")
        self.assertNotIn("BIZUD", out)
        self.assertRegex(out, "NotoSerifCJK|HaranoAjiMincho")

    def test_fonts(self):
        out = self.check("fonts")
        self.assertIn("HaranoAjiGothic-Medium", out)
        self.assertIn("HaranoAjiGothic-Heavy", out)
        self.assertIn("LMSans10-Regular", out)

    def test_b5_is_jis_and_landscape(self):
        self.assertEqual(script("validate.py", self.base / "b5" / "main.pdf").returncode, 1)
        for name in ("b5", "b5-geometry"):
            with self.subTest(name):
                self.check(name, "--allow-other-size")
                info = subprocess.run(["pdfinfo", str(self.base / name / "main.pdf")],
                                      capture_output=True, text=True).stdout
                size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
                self.assertAlmostEqual(float(size.group(1)), 257 / 25.4 * 72, delta=1)
                self.assertAlmostEqual(float(size.group(2)), 182 / 25.4 * 72, delta=1)
        width = re.search(r"WIDTH=([\d.]+)pt", self.results["b5-geometry"].stdout)
        self.assertAlmostEqual(float(width.group(1)), (257 - 60) / 25.4 * 72.27, delta=1)

    def test_mincho_headings(self):
        for name in ("mincho", "report"):
            with self.subTest(name):
                out = self.check(name)
                self.assertIn("HaranoAjiMincho-Bold", out)
                self.assertNotIn("Gothic", out)

    def test_font_files_in_a_directory(self):
        out = self.check("path")
        self.assertIn("HaranoAjiMincho-Regular", out)
        self.assertIn("HaranoAjiMincho-Bold", out)
        self.assertEqual(self.results["path-missing"].returncode, 1)
        self.assertIn("Font 'None.otf' not found", errors(self.results["path-missing"].stdout))

    def test_iso_b5_is_reported(self):
        self.assertEqual(self.results["iso-b5"].returncode, 0)
        report = script("validate.py", self.base / "iso-b5" / "main.pdf", "--allow-other-size")
        self.assertEqual(report.returncode, 1)
        self.assertIn("ISO B", report.stdout)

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
