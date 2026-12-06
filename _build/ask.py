#!/usr/bin/env python3
"""agy（Antigravity CLI）に、事実のメモと枠を渡して文章を書かせる。

使い方:
  python3 _build/ask.py glossary <アプリのリポジトリ>   # 用語表 glossary.json を作り直す
  python3 _build/ask.py request                        # 依頼文 requests/<言語>/<ページ>.md を作る
  python3 _build/ask.py run <言語> <ページ>             # agy を1回呼ぶ。返ってきたままを content/<言語>/<ページ>.json に置く
  python3 _build/ask.py check                          # 返ってきた JSON が枠どおりかを調べる
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from pages import CAPTIONS, LABELS, LANGS, PAGES  # noqa: E402

XC = {"en": "en", "ko": "ko", "zh-hans": "zh-Hans", "zh-hant": "zh-Hant"}


def glossary(app_repo):
    data = json.loads((Path(app_repo) / "ThinkPinkBunlog/Localizable.xcstrings").read_text(encoding="utf-8"))["strings"]
    out = {lang: {} for lang in XC}
    missing = []
    for key, entry in sorted(data.items()):
        if not key or len(key) > 16 or "%" in key or "\n" in key:
            continue
        locs = entry.get("localizations", {})
        for lang, code in XC.items():
            value = locs.get(code, {}).get("stringUnit", {}).get("value")
            if value:
                out[lang][key] = value
    for label in LABELS:
        for lang in XC:
            if label not in out[lang]:
                missing.append(f"{lang}: {label}")
    (HERE / "glossary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("glossary", {k: len(v) for k, v in out.items()}, "missing", missing)


ORIGIN_FACT = "- 名前の由来: bunlog は、日本語で文房具を意味する bunbōgu（文房具）と、log を合わせた造語。\n"
ORIGIN_SLOT = ("origin", "text", None, "名前の由来を伝える一文。大見出しの下の紹介のあとに、小さく添える。事実のメモの「名前の由来」だけをもとにする。1文")
NAME_RULE = ("- アプリの名前は、どの言語でも小文字の bunlog と書く。読み方や発音を表す当て字・音訳（カタカナ、ハングル、漢字、boon-log のような綴り）は書かない。\n")


def spec_for(lang, page):
    """日本語以外では、読みがなを外し、トップに名前の由来の枠を足す。"""
    spec = dict(PAGES[page])
    if lang != "ja":
        spec["facts"] = spec["facts"].replace("bunlog（読みはブンログ）", "bunlog")
        if page == "top":
            spec["facts"] = spec["facts"].rstrip() + "\n" + ORIGIN_FACT
            spec["slots"] = [x if x[0] != "hero_lead" else (x[0], x[1], x[2], x[3].replace("bunlog の読み方、", ""))
                             for x in spec["slots"]]
            i = [x[0] for x in spec["slots"]].index("hero_lead") + 1
            spec["slots"] = spec["slots"][:i] + [ORIGIN_SLOT] + spec["slots"][i:]
    return spec


def slot_lines(slots):
    rows = []
    for sid, kind, n, what in slots:
        form = {"text": "文字列", "lines": "行ごとの文字列の配列", "list": f"文字列の配列（ちょうど {n} 個）"}[kind]
        rows.append(f'- "{sid}"（{form}）: {what}')
    return "\n".join(rows)


def request(lang, page):
    cfg, spec, cap = LANGS[lang], spec_for(lang, page), CAPTIONS[lang]
    gloss = ""
    if lang != "ja":
        table = json.loads((HERE / "glossary.json").read_text(encoding="utf-8"))[lang]
        gloss = ("\n## 用語表（アプリの画面に出ている、この言語の表記。左が日本語、右がこの言語）\n"
                 "事実のメモに出てくる語が左にあれば、右の表記をそのまま使う。「」でくくった画面のラベルは必ず右の表記にする。\n\n"
                 + "\n".join(f"- {k} → {v}" for k, v in table.items()) + "\n")
    fixed = ""
    if page == "top":
        fixed = ("\n## 固定の見出し（オーナーが書いた、アプリの紹介画像の見出し。このページにそのまま置く。書き換えない）\n"
                 f"- hero（大見出し）: {cap['hero']!r}\n- items: {cap['items']!r}\n- items の添え書き: {cap['items_note']!r}\n"
                 f"- deco: {cap['deco']!r}\n- money: {cap['money']!r}\n- pro: {cap['pro']!r}\n"
                 "deco と money は、紹介画像では次の画像へ続く言い方で終わっている。このページでは節の見出しとして単独で読むので、"
                 "枠 deco_h2 と money_h2 に、読み切れる形の案を書く。\n")
    sample = "\n".join(f"  - {v!r}" for v in cap.values())
    return f"""ツールは使わず、ファイルも読まず、この本文だけで答えてください。コマンドも実行しないでください。

# 依頼: bunlog の公式サイトの文章を書く（{cfg['write']}・ページ「{page}」）

あなたは、文房具の管理アプリ bunlog の公式サイトに載せる文章を書きます。書く言語は {cfg['write']} です。
ほかの言語からの翻訳ではなく、下の「事実のメモ」から、この言語で書き起こしてください（メモは日本語の箇条書きですが、材料であって原文ではありません）。

## 読み手と調子
- 読み手: 文房具や手帳、シールを集めるのが好きな人。アプリに詳しいとは限らない。
- アプリの位置づけ: 文房具の管理アプリ。色で探す機能は、機能の1つであって主題ではない。
- 調子の見本（オーナーが書いた、アプリの紹介画像の見出し）:
{sample}
  話しかけるようで、少し砕けていて、短い。見出しや短い文言はこの調子に寄せる。手順や説明は、同じ人が落ち着いて教えている感じで、平易に。
- その言語の文房具好きが読んで自然な文にする。機械的な直訳調、宣伝文句、あいさつ、まとめの一文、説明のしすぎは要らない。

## 守ること
- 事実のメモにないことを書かない。数字、回数、上限、順番を変えない。
- 英字のラベル（Owned / Wish / Archive / Items / Deco / Money / Account / Photos / Category / Name / Colors / Collection / Purchases / Tags / Details / Notes / Status / month / year）と、bunlog / bunlog Pro / App Store / Safari / iCloud / iPhone / iPad / Apple Account は、どの言語でもこの表記のまま。
- 画面のラベルを文中に書くときは **ラベル** のように ** で囲む（英字のラベルも、用語表の語も）。それ以外の装飾や Markdown は使わない。
- リンクは、枠の説明に書いてある [語](…) の形だけ。
- 見出しは、それだけ読んで意味が通る形にする（読点や「〜したり、」のような、続きを待つ形で終わらない）。
- 長さの目安は日本語の字数。ほかの言語では、同じくらいの情報量にする。
- 個人の名前やメールアドレスを書かない。
{NAME_RULE if lang != 'ja' else ''}
## 事実のメモ
{spec['facts'].strip()}
{gloss}{fixed}
## 枠（この id をキーにした JSON を返す）
{slot_lines(spec['slots'])}

## 返し方
JSON オブジェクト1つだけを返す。キーは上の id すべて。前置き、説明、コードフェンスは付けない。
"""


def write_requests():
    for lang in LANGS:
        for page in PAGES:
            f = HERE / "requests" / lang / f"{page}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(request(lang, page), encoding="utf-8")
    print("requests written")


def problems(lang, page, data):
    out = []
    for sid, kind, n, _ in spec_for(lang, page)["slots"]:
        v = data.get(sid)
        if v is None:
            out.append(f"{sid}: 無い")
        elif kind == "text" and not isinstance(v, str):
            out.append(f"{sid}: 文字列でない")
        elif kind == "lines" and not (isinstance(v, list) and v and all(isinstance(x, str) for x in v)):
            out.append(f"{sid}: 行の配列でない")
        elif kind == "list" and not (isinstance(v, list) and len(v) == n and all(isinstance(x, str) for x in v)):
            out.append(f"{sid}: 配列の個数が {n} でない")
    blob = json.dumps(data, ensure_ascii=False)
    if lang != "ja" and re.search(r"boon|ブンログ|분로그|붕로그|文洛|本洛|[Bb]un-log|Bunlog", blob):
        out.append("名前の当て字や大文字の表記があるかもしれない")
    if "@" in blob:
        out.append("メールアドレスらしきものがある")
    return out


def run(lang, page):
    req = (HERE / "requests" / lang / f"{page}.md").read_text(encoding="utf-8")
    res = subprocess.run(["agy", "--print-timeout", "600s", "-p", req], capture_output=True, text=True, timeout=700)
    raw = res.stdout.strip()
    m = re.search(r"\{.*\}", raw, re.S)
    out = HERE / "content" / lang / f"{page}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(m.group(0))
    except Exception:
        (out.with_suffix(".failed.txt")).write_text(raw + "\n---stderr---\n" + res.stderr, encoding="utf-8")
        print("FAILED", lang, page)
        return 1
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ok", lang, page, problems(lang, page, data) or "")
    return 0


def check():
    bad = 0
    for lang in LANGS:
        for page in PAGES:
            f = HERE / "content" / lang / f"{page}.json"
            if not f.exists():
                print("missing", lang, page)
                bad += 1
                continue
            p = problems(lang, page, json.loads(f.read_text(encoding="utf-8")))
            if p:
                print(lang, page, p)
                bad += 1
    print("problems", bad)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "glossary":
        glossary(sys.argv[2])
    elif cmd == "request":
        write_requests()
    elif cmd == "run":
        sys.exit(run(sys.argv[2], sys.argv[3]))
    elif cmd == "check":
        check()
