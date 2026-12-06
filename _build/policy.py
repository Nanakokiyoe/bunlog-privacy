"""プライバシーポリシー。日本語の原文（policy/ja.html）は一字も変えずに組み、ほかの言語は agy に節ごとに訳させる。

  python3 _build/policy.py request        依頼文を書き出す（requests/<言語>/privacy-policy.md）
  python3 _build/policy.py run <言語>      agy に投げ、戻りを policy/<言語>.txt にそのまま置く
  python3 _build/policy.py check          節の数、タグの並び、変えてはいけない語を原文と突き合わせる
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "policy" / "ja.html"
LANG_NAME = {"en": "英語", "ko": "韓国語", "zh-hans": "中国語（簡体字）", "zh-hant": "中国語（繁体字。台湾・香港の読み手）"}
XC = {"en": "en", "ko": "ko", "zh-hans": "zh-hans", "zh-hant": "zh-hant"}
KEEP = ["Think Pink (Japan)", "bunlog", "bunlog Pro", "support@think-pink.net", "Apple Inc.", "iCloud", "CloudKit",
        "App Store", "Safari", "Apple Account", "2026"]
EXTRA = ["notice", "toc_label", "desc"]


def source():
    """原文を節に分ける。0 = 題と前文、1〜11 = 各条、12 = 制定日。"""
    html = SRC.read_text(encoding="utf-8")
    body = html[html.index("<h1>"):html.index("<footer>")].strip()
    parts = re.split(r"(?=<h2>)", body)
    last, date = parts[-1].rsplit("<p>", 1)
    parts[-1] = last.rstrip()
    parts.append("<p>" + date.strip())
    return [p.strip() for p in parts]


def text_of(html):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html))


def tags(html):
    return re.findall(r"</?([a-z0-9]+)", html)


def gloss(lang, src_text):
    g = json.loads((HERE / "glossary.json").read_text(encoding="utf-8")).get(XC[lang], {})
    return "".join(f"- {k} → {v}\n" for k, v in g.items() if len(k) >= 2 and k in src_text)


def request(lang):
    secs = source()
    if lang == "ja":
        return f"""ツールは使わず、ファイルも読まず、この本文だけで答える。

文房具の管理アプリ bunlog の公式サイトにある、プライバシーポリシーのページ（日本語）に添える、短い文言を2つ書いてほしい。ポリシーの本文は変えないので、本文は書かない。

## 書くもの
- toc_label: ページの上に置く目次の見出し。数文字。
- desc: 検索結果に出るページの説明。1文。ポリシーに書いてあることだけを言う。砕けた調子にしない。個人の名前やメールアドレスを書かない。

## ポリシーの本文（参考。ここからは変えない）
{chr(10).join(secs)}

## 返し方
次の形だけを返す。前置きや説明は付けない。

=== toc_label ===
（ここに書く）
=== desc ===
（ここに書く）
"""
    blocks = "\n".join(f"=== {i} ===\n{s}" for i, s in enumerate(secs))
    return f"""ツールは使わず、ファイルも読まず、この本文だけで答える。

文房具の管理アプリ bunlog のプライバシーポリシー（日本語）を、{LANG_NAME[lang]}に翻訳してほしい。これは法的な文書である。

## 決まり
- 日本語の原文に忠実に訳す。意訳、要約、省略、追加をしない。砕けた調子にしない。その言語のプライバシーポリシーとして自然で、正確な書き言葉にする。
- 原文は「=== 番号 ===」で区切った {len(secs)} 個の節になっている。同じ番号、同じ数、同じ順で返す。節をまとめたり分けたりしない。
- HTML のタグ（h1, h2, p, ul, li, strong, a, br）は、原文と同じ種類を、同じ数、同じ順で残す。タグの中の文だけを訳す。属性（href など）は変えない。
- 見出しの条の番号（「1.」〜「11.」）は原文どおり。ほかの条を指している所（例: 下記「5. …」）は、訳した見出しと同じ言い方にする。
- 次の語は原文の綴りのまま書く: {", ".join(KEEP)}。メールアドレス、事業者名、日付の数字（2026年11月8日）は変えない。日付の書き方はその言語のふつうの形でよい。
- アプリの名前は小文字の bunlog。読み方の当て字を足さない。
- 「個人情報保護法」は日本の法律を指す。その言語で日本の法律とわかる形で訳す。
- アプリやiPhoneの画面に出る言葉は、下の「アプリ内の用語」と、その言語の iOS の表記に合わせる。
- 訳注や説明を足さない。

## アプリ内の用語（日本語 → この言語）
{gloss(lang, text_of("".join(secs)))}
## あわせて書くもの（翻訳ではなく、この言語で書く）
- notice: ページの冒頭に置く一文。趣旨は「この翻訳は参考のためのもので、内容に違いがある場合は日本語版が優先する」。文中の「日本語版」にあたる語を [語](ja) の形で書く（リンクになる）。1〜2文。
- toc_label: 目次の見出し。1〜2語。
- desc: 検索結果に出るこのページの説明。1文。ポリシーに書いてあることだけを言う。

## 原文
{blocks}

## 返し方
次の形だけを返す。前置きや説明、コードブロックの囲みは付けない。

=== 0 ===
（訳した HTML）
…（=== {len(secs) - 1} === まで）
=== notice ===
…
=== toc_label ===
…
=== desc ===
…
"""


def parse(raw):
    raw = re.sub(r"^```\w*\s*$", "", raw, flags=re.M)
    bits = re.split(r"^=== *([\w]+) *===[ \t]*$", raw, flags=re.M)
    return {bits[i]: bits[i + 1].strip() for i in range(1, len(bits) - 1, 2)}


def load(lang):
    f = HERE / "policy" / f"{lang}.txt"
    return parse(f.read_text(encoding="utf-8")) if f.exists() else None


def problems(lang, d):
    out = []
    if lang == "ja":
        return [f"{k} がない" for k in ("toc_label", "desc") if not d.get(k)]
    secs = source()
    nums = [k for k in d if k.isdigit()]
    if nums != [str(i) for i in range(len(secs))]:
        return [f"節の数か順が違う: {nums}"]
    for i, s in enumerate(secs):
        t = d[str(i)]
        if tags(t) != tags(s):
            out.append(f"節{i}: タグの並びが違う {tags(t)} / {tags(s)}")
        if re.findall(r'href="[^"]*"', t) != re.findall(r'href="[^"]*"', s):
            out.append(f"節{i}: href が違う")
        if 1 <= i <= 11 and not re.match(rf"<h2>{i}\. ?\S", t):
            out.append(f"節{i}: 条の番号が違う")
        for k in KEEP:
            if t.count(k) < s.count(k) and not (k == "bunlog" and t.count("bunlog") >= s.count("bunlog")):
                out.append(f"節{i}: 「{k}」の数が減っている（{s.count(k)} → {t.count(k)}）")
        for n in re.findall(r"\d+", text_of(s)):
            if n not in re.findall(r"\d+", text_of(t)) and not (i == 12 and n == "11" and "November" in t):  # 英語は月を語で書く
                out.append(f"節{i}: 数字 {n} がない")
    h5 = re.sub(r"<[^>]+>", "", d["5"].split("</h2>")[0]).strip()
    if h5 not in d["4"]:
        out.append(f"節4: 第5条の見出し「{h5}」と同じ言い方で指していない")
    blob = "".join(d.values())
    if re.search(r"boon|ブンログ|분로그|붕로그|[Bb]un-log|Bunlog", blob):
        out.append("名前の当て字や大文字の表記があるかもしれない")
    for k in EXTRA:
        if not d.get(k):
            out.append(f"{k} がない")
    if "](ja)" not in d.get("notice", ""):
        out.append("notice に日本語版へのリンクがない")
    return out


def run(lang):
    req = request(lang)
    res = subprocess.run(["agy", "--print-timeout", "600s", "-p", req], capture_output=True, text=True, timeout=700)
    raw = res.stdout.strip()
    d = parse(raw)
    out = HERE / "policy" / f"{lang}.txt"
    if not d:
        out.with_suffix(".failed.txt").write_text(raw + "\n---stderr---\n" + res.stderr, encoding="utf-8")
        print("FAILED", lang)
        return 1
    out.write_text(raw + "\n", encoding="utf-8")
    print("ok", lang, problems(lang, d) or "")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "request":
        for lang in ["ja"] + list(LANG_NAME):
            f = HERE / "requests" / lang / "privacy-policy.md"
            f.write_text(request(lang), encoding="utf-8")
        print("requests written")
    elif cmd == "run":
        sys.exit(run(sys.argv[2]))
    elif cmd == "check":
        for lang in ["ja"] + list(LANG_NAME):
            d = load(lang)
            print(lang, "missing" if d is None else (problems(lang, d) or "ok"))
