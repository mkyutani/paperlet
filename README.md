# paperlet

報告書・調査資料・政策文書・論文など、日本語の長い文書を、AI エージェントに執筆・組版してもらうためのプラグイン。名前は「小さな paper」を表す。
原稿を LaTeX（LuaLaTeX + LuaTeX-ja）で組版し、検査済みの PDF と、編集できる TeX のソースを作成する。

- **特定の CLI や製品に依存しない。** [Agent Plugins](https://agent-plugins.org/) と
  [Agent Skills](https://agentskills.io/) の形式に従い、手順は特定のエージェントの機能を前提にしない。
- **書体とレイアウトを指定できる。** 和文と欧文の書体、文字の大きさ、余白、行間、用紙、段組み、見出しの書体。
- **指定した書体が無ければエラーにする。** 指定が無いときの和文は BIZ UDP明朝・BIZ UDPゴシックで、無い環境では Noto CJK、原ノ味の順に使う。

## 必要なもの

| もの | 用途 | Debian / Ubuntu |
| --- | --- | --- |
| LuaLaTeX と LuaTeX-ja | 組版 | `texlive-luatex` `texlive-lang-japanese` `texlive-latex-extra` |
| Poppler | PDF の検査 | `poppler-utils` |
| Python 3 | 同梱のスクリプト。標準ライブラリだけを使う | `python3` |

## インストール

### Claude Code

```
/plugin marketplace add mkyutani/paperlet
/plugin install paperlet@paperlet
```

### Codex

```
codex plugin marketplace add mkyutani/paperlet
```

追加後、プラグインの一覧から paperlet をインストールする。

### その他のエージェント

- Agent Plugins に対応していれば、`plugins/paperlet/` をプラグインとして読み込む。
- Agent Skills に対応していれば、`plugins/paperlet/skills/paperlet/` を、そのエージェントのスキルのディレクトリにコピーする。
- どちらにも対応していなければ、`plugins/paperlet/skills/paperlet/SKILL.md` を読んで従うよう指示する。

## 使い方

エージェントに、普段の言葉で依頼する。

> 地方自治体の生成 AI 利用について、1 万字程度の調査報告書を PDF で作成して。
> 本文は BIZ UD 明朝、見出しは BIZ UD ゴシック、余白は上下 30mm で。

エージェントは、書体などの指定を `main.tex` に次のように書く。

```latex
\paperletsetup{
  ja-main-font = {BIZ UDMincho},
  ja-main-font-options = {BoldFont={BIZ UDGothic Bold}},
  ja-sans-font = {BIZ UDGothic},
  geometry = {top=30mm, bottom=30mm},
}
```

指定できる項目の一覧は [layout.md](plugins/paperlet/skills/paperlet/references/layout.md) にある。

エージェントを使わず、ひな型だけを使うこともできる。
[assets/](plugins/paperlet/skills/paperlet/assets/) の 2 つのファイルをコピーして編集し、次を実行する。

```bash
python3 plugins/paperlet/skills/paperlet/scripts/build.py path/to/main.tex
python3 plugins/paperlet/skills/paperlet/scripts/validate.py path/to/main.pdf
```

## テスト

```bash
python3 -m unittest discover -s tests
```

ひな型を実際に組版し、書体・用紙・文献の処理を確かめる。

## ライセンス

[MIT](LICENSE)
