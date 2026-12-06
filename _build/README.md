# サイトの作り方

HTML は `python3 _build/build.py` で書き出す（テンプレートは build.py、文言は content/<言語>/<ページ>.json）。
出力した HTML をコミットして GitHub Pages に置く。`_build/` は Jekyll が公開しない。

文章は Antigravity CLI（agy）が書く。Claude は書かない・言い回しを直さない。
- `pages.py`: ページごとの事実のメモ（facts）と枠（slots）。直すのはここ。
- `glossary.json`: アプリの翻訳（Localizable.xcstrings）から抜いた用語表。`python3 _build/ask.py glossary <アプリのリポジトリ>`
- `requests/<言語>/<ページ>.md`: agy に渡す依頼文。`python3 _build/ask.py request`
- `content/<言語>/<ページ>.json`: agy が返したまま。`python3 _build/ask.py run <言語> <ページ>`、点検は `check`
- 文言が全ページそろった言語だけが書き出される（hreflang・言語の切り替え・sitemap も同じ）。
