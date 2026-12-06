# サイトの作り方

HTML は `python3 _build/build.py` で書き出す（テンプレートは build.py、文言は content/<言語>/<ページ>.json）。
出力した HTML をコミットして GitHub Pages に置く。`_build/` は Jekyll が公開しない。

文章は Antigravity CLI（agy）が書く。Claude は書かない・言い回しを直さない。
- `pages.py`: ページごとの事実のメモ（facts）と枠（slots）。直すのはここ。
- `glossary.json`: アプリの翻訳（Localizable.xcstrings）から抜いた用語表。`python3 _build/ask.py glossary <アプリのリポジトリ>`
- `requests/<言語>/<ページ>.md`: agy に渡す依頼文。`python3 _build/ask.py request`
- `content/<言語>/<ページ>.json`: agy が返したまま。`python3 _build/ask.py run <言語> <ページ>`、点検は `check`
- 文言が全ページそろった言語だけが書き出される（hreflang・言語の切り替え・sitemap も同じ）。

## プライバシーポリシー

- 日本語の原文は `_build/policy/ja.html`（組み直す前のページそのまま）。本文は一字も変えずに `build.py` が同じ見た目へ組む。文面を変えるときはこのファイルを直す。
- ほかの言語は `python3 _build/policy.py run <言語>` で agy に節ごとに訳させ、戻りを `_build/policy/<言語>.txt` にそのまま置く。
- `python3 _build/policy.py check` で、節の数、タグの並び、条の番号、事業者名・メールアドレス・日付などを原文と突き合わせる。通らない言語は書き出されない。
- 訳は母語話者と法務の確認を受けていない。各言語版の冒頭に「日本語版が優先する」旨の一文を置いている。

## 検索結果用の説明文と、共有時の画像

- 説明文（meta description）は、ページ内の文とは別に `python3 _build/desc.py run <言語>` で agy に書かせる（戻りは `_build/desc/<言語>.txt`）。長さの目安は `desc.py` の `LEN`。無いページは、ページ内の一文を使う。
- 共有時の画像は `python3 _build/og.py` で言語ごとに作る（`assets/img/og-<言語>.jpg`、1200×630）。大見出しや画面の画像を変えたら作り直す。古い `assets/img/og.jpg` はどのページからも指していない。
