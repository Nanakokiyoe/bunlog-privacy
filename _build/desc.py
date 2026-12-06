"""検索結果に出る説明文（meta description）。ページの本文とは別に、長さをそろえて agy に書かせる。

  python3 _build/desc.py request        依頼文を書き出す（requests/<言語>/desc.md）
  python3 _build/desc.py run <言語>      agy に投げ、戻りを desc/<言語>.txt にそのまま置く
  python3 _build/desc.py check          枠がそろっているか、長さが目安に入っているかを見る
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from pages import COMMON_FACTS, GUIDES, LANGS, PAGES  # noqa: E402
import policy  # noqa: E402

# 言語ごとの、書くページと長さ（字数。下限, 上限）
LEN = {"ja": (80, 110), "ko": (70, 110), "zh-hans": (60, 90), "zh-hant": (60, 90), "en": (110, 150)}
WHICH = {"ja": list(GUIDES), "ko": list(GUIDES), "zh-hans": list(GUIDES), "zh-hant": list(GUIDES),
         "en": ["index", "privacy-policy"]}


def content(lang, page):
    return json.loads((HERE / "content" / lang / f"{page}.json").read_text(encoding="utf-8"))


def request(lang):
    lo, hi = LEN[lang]
    blocks = []
    for slug in WHICH[lang]:
        if slug == "index":
            C = content(lang, "common")
            body = ("- 使い方ガイドの一覧ページ。ガイドは8本: " + " / ".join(content(lang, s)["title"] for s in GUIDES)
                    + f"\n- このページの題（この言語）: {C['index_h1']}")
        elif slug == "privacy-policy":
            P = policy.load(lang)
            body = ("- プライバシーポリシーのページ。条の見出し: "
                    + " / ".join(re.sub(r"<[^>]+>", "", P[str(i)].split("</h2>")[0]).strip() for i in range(1, 12))
                    + "\n- 要点: 個人情報を集めない / データは端末と、本人の iCloud に保存される / 広告・解析などの外部の情報収集モジュールを使っていない"
                    + "\n- 砕けた調子にしない。ポリシーに書いてあることだけを言う。")
        else:
            D = content(lang, slug)
            body = PAGES[slug]["facts"].strip() + f"\n- このページの題（この言語）: {D['title']}\n- 題の下の一文（この言語。言葉づかいをそろえる）: {D['summary']}"
        blocks.append(f"### {slug}\n{body}")
    name_rule = "" if lang == "ja" else "- アプリの名前は小文字の bunlog。読み方の当て字を足さない。\n"
    return f"""ツールは使わず、ファイルも読まず、この本文だけで答えてください。コマンドも実行しないでください。

# 依頼: bunlog の公式サイトの、検索結果に出る説明文を書く（{LANGS[lang]['write']}）

文房具の管理アプリ bunlog の公式サイトの各ページに付ける、説明文（meta description）を書きます。検索結果で題の下に出る文です。
ほかの言語からの翻訳ではなく、下の「事実のメモ」から、この言語で書き起こしてください。

## 守ること
- 1ページにつき1つ。長さは {lo}〜{hi} 字（空白と記号も数える）。{hi} 字を超えない。検索結果で途中で切れない長さにする。
- そのページで何がわかるかを、具体的に言う。どのページにも使える文にしない。アプリの名前 bunlog を1回入れる。
- 事実のメモにないことを書かない。数字、回数、上限を変えない。
- 英字のラベル（Owned / Wish / Archive / Items / Deco / Money）と、bunlog / bunlog Pro / App Store / Safari / iCloud / iPhone / iPad は、この表記のまま。
- 装飾、Markdown、かぎかっこでの強調、絵文字は使わない。宣伝文句やあいさつは要らない。
- 個人の名前やメールアドレスを書かない。
{name_rule}
## アプリについて
{COMMON_FACTS.strip() if lang == "ja" else COMMON_FACTS.strip().replace("bunlog（読みはブンログ）", "bunlog")}

## 事実のメモ（ページごと）
{chr(10).join(blocks)}

## 返し方
次の形だけを返す。前置きや説明、コードブロックの囲みは付けない。

{chr(10).join(f"=== {s} ==={chr(10)}（ここに書く）" for s in WHICH[lang])}
"""


def load(lang):
    f = HERE / "desc" / f"{lang}.txt"
    if not f.exists():
        return {}
    bits = re.split(r"^=== *([\w-]+) *===[ \t]*$", f.read_text(encoding="utf-8"), flags=re.M)
    return {bits[i]: " ".join(bits[i + 1].split()) for i in range(1, len(bits) - 1, 2)}


def problems(lang, d):
    lo, hi = LEN[lang]
    out = [f"{s} がない" for s in WHICH[lang] if not d.get(s)]
    out += [f"{s}: {len(v)}字（目安 {lo}〜{hi}）" for s, v in d.items() if not lo <= len(v) <= hi]
    out += [f"{s}: 装飾や当て字があるかもしれない" for s, v in d.items()
            if re.search(r"\*\*|\]\(|boon|분로그|Bunlog|@", v) or (lang != "ja" and "ブンログ" in v)]
    return out


def run(lang):
    res = subprocess.run(["agy", "--print-timeout", "600s", "-p", request(lang)], capture_output=True, text=True, timeout=700)
    raw = re.sub(r"^```\w*\s*$", "", res.stdout.strip(), flags=re.M)
    out = HERE / "desc" / f"{lang}.txt"
    if "===" not in raw:
        out.with_suffix(".failed.txt").write_text(raw + "\n---stderr---\n" + res.stderr, encoding="utf-8")
        print("FAILED", lang)
        return 1
    out.write_text(raw + "\n", encoding="utf-8")
    print("ok", lang, problems(lang, load(lang)) or "")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "request":
        for lang in LANGS:
            (HERE / "requests" / lang / "desc.md").write_text(request(lang), encoding="utf-8")
        print("requests written")
    elif cmd == "run":
        sys.exit(run(sys.argv[2]))
    elif cmd == "check":
        for lang in LANGS:
            d = load(lang)
            print(lang, problems(lang, d) or "ok", {k: len(v) for k, v in d.items()})
