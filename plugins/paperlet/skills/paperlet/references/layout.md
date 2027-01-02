# 書体とレイアウトの指定

## 書体・見出し・行間・余白

`main.tex` のプリアンブルで、`\usepackage{paperlet}` の後に `\paperletsetup` を書く。必要なキーだけを指定する。

```latex
\paperletsetup{
  ja-main-font = {BIZ UDMincho},
  ja-main-font-options = {BoldFont={BIZ UDGothic Bold}},
  ja-sans-font = {BIZ UDGothic},
  main-font = {TeX Gyre Termes},
  line-spread = 1.1,
  geometry = {top=30mm, bottom=30mm, left=25mm, right=25mm},
}
```

| キー | 内容 | 既定 |
| --- | --- | --- |
| `ja-main-font` | 和文の本文（明朝） | BIZ UDPMincho（太字は BIZ UDPGothic Bold）。無ければ Noto Serif CJK JP、原ノ味明朝の順 |
| `ja-sans-font` | 和文のゴシック（見出し、`\textsf`） | BIZ UDPGothic。無ければ Noto Sans CJK JP、原ノ味角ゴシックの順 |
| `ja-mono-font` | 和文の等幅（`\texttt`） | LuaTeX-ja の既定 |
| `main-font` | 欧文と数字の本文 | Latin Modern Roman |
| `sans-font` | 欧文のサンセリフ | Latin Modern Sans |
| `mono-font` | 欧文の等幅 | Latin Modern Mono |
| 各キーに `-options` を付けたもの | fontspec のオプション（`BoldFont`、`Scale` など） | 無し |
| `heading` | 見出しの書体。`gothic` または `mincho` | `gothic` |
| `line-spread` | 行送りの倍率。`1.0` で jlreq の既定（文字の大きさの 1.7 倍） | `1.0` |
| `geometry` | 余白。geometry パッケージのキー | jlreq の版面（A4・11pt では 1 行 40 字）。指定の無い辺も jlreq の値になる |

- 指定した書体が見つからないときは、代替せずエラーになる。別の書体に変更する前に、ユーザーに確認する。
- 太字の無い書体（BIZ UDMincho など）では、`BoldFont` にゴシックの太字を `BIZ UDGothic Bold` のように指定する。指定しないと `\textbf` が太字にならないことがある。`Bold` を省くと標準の太さになる。
- 既定の BIZ UDP はプロポーショナルで、文字の位置が行ごとに縦にそろわない。そろえるときは、等幅の BIZ UDMincho・BIZ UDGothic などを指定する。
- `heading = mincho` の見出しは、本文の書体の太字になる。既定の BIZ UDP明朝では太字をゴシックで代用しているため、和文の見出しはゴシックのままになる。明朝にするときは、太字のある明朝を `ja-main-font` に指定する。
- 和文と欧文は別に指定する。和文のキーだけを変更しても、英数字の書体は変わらない。
- 数式の書体は変わらない。変更が必要なときは、`main.tex` で `unicode-math` を読み込んで `\setmathfont` を使う。
- 既定の書体は環境によって異なる。複数の環境で同じ PDF を作成するときは、書体を明示する。

### 使用できる書体を調べる

```bash
luaotfload-tool --find="BIZ UDMincho"   # TeX から見えるか（TeX Live に付属）
fc-list :lang=ja family                 # 日本語の書体の一覧（fontconfig がある環境）
```

書体をインストールした直後に見つからないときは、`luaotfload-tool --update` を実行する。

インストールしていない書体は、ファイルで指定できる。書体のファイルを作業ディレクトリの `fonts/` に置く場合は次のように書く。

```latex
\paperletsetup{
  ja-main-font = {MyMincho-Regular.otf},
  ja-main-font-options = {Path=./fonts/, BoldFont=MyMincho-Bold.otf},
}
```

書体のファイルを納品物に含めるときは、書体の利用許諾を確認する。

## 文字の大きさ・用紙・段組み

`\documentclass` のオプションで指定する。

```latex
\documentclass[paper=b5j,10pt,twocolumn]{jlreq}
```

| 項目 | オプションの例 |
| --- | --- |
| 本文の大きさ | `10pt`、`11pt`、`12pt` |
| 用紙 | `paper=a4paper`、`paper=b5j`（JIS 判）。`b5paper` は ISO 判になり、`paper=` を付けない `b5j` は無視される |
| 横置き | `landscape` |
| 段組み | `twocolumn` |
| 独立した表紙 | `titlepage` |
| 章のある文書 | `report`、`book`。`\chapter` を使える。`book` では `abstract` 環境を使えない |
