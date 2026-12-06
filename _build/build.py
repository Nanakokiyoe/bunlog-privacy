#!/usr/bin/env python3
"""bunlog サイトの静的 HTML を、テンプレート（このファイル）と言語ごとの文言（content/<言語>/<ページ>.json）から書き出す。

使い方: python3 _build/build.py        （リポジトリの直下に、5言語ぶんの HTML と sitemap.xml / robots.txt を書く）
出力した HTML をコミットして、GitHub Pages にそのまま置く（_build/ は Jekyll が公開しない）。
文言は agy が書いたもの。直すときは content を手で書き換えず、pages.py の事実のメモと枠を直して ask.py で書かせ直す。
"""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
from pages import CAPTIONS, GUIDES, LANGS, PAGES, SHOTS  # noqa: E402
import desc  # noqa: E402
import policy  # noqa: E402

DESC = {l: desc.load(l) for l in LANGS}  # 検索結果用の説明文（無いページは、ページ内の一文を使う）

BASE = "https://bunlog.think-pink.net"
APP_ID = "6807839165"
TODAY = "2026-12-06"
# 日本語はこれまでどおり日本のストア。ほかの言語は国を決めない URL（開いた人の国のストアに振り分けられる）。
STORE = {"ja": f"https://apps.apple.com/jp/app/bunlog/id{APP_ID}"}
STORE_ANY = f"https://apps.apple.com/app/id{APP_ID}"
XDEFAULT = "en"
TAPES = ["tape-pink", "tape-cream", "tape-sage"]
# 見出しの行の組み方（言葉は紹介画像のまま。日本語は横幅に合わせて行を分け直している）
HEAD_LINES = {
    "ja": {"hero": ["自分の文具を", "スマホに入れて", "持ち歩こう♪"],
           "items": ["持っている文具・", "欲しい文具が", "すぐにわかる"]},
}
SEP = {"ja": "｜", "zh-hans": "｜", "zh-hant": "｜", "en": " | ", "ko": " | "}


def load(lang, page):
    return json.loads((HERE / "content" / lang / f"{page}.json").read_text(encoding="utf-8"))


def esc(s):
    """属性・title・meta など、装飾を置けない場所用。記法（** と [語](行き先)）を外すだけで、言葉には触れない。"""
    s = re.sub(r"\[([^\]]+)\]\([a-z:\-]+\)", r"\1", s.replace("**", ""))
    return html.escape(s, quote=True)


def url(lang, path):
    return LANGS[lang]["prefix"] + path


def rich(s, lang):
    """agy の文の中の記法（**ラベル**、[語](行き先)）だけを HTML にする。言葉には触れない。"""
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)

    def link(m):
        text, dest = m.group(1), m.group(2)
        if dest.startswith("guide:"):
            href = url(lang, f"/guide/{dest[6:]}/")
        else:
            href = {"top": url(lang, "/"), "guides": url(lang, "/guide/"), "privacy": url(lang, "/privacy-policy/")}[dest]
        return f'<a href="{href}">{text}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([a-z:\-]+)\)", link, s)
    return s


def head_lines(lang, key, lines=None):
    lines = lines or HEAD_LINES.get(lang, {}).get(key) or CAPTIONS[lang][key].split("\n")
    return [esc(x) for x in lines]


def heading(lines, em_last=False):
    spans = [f"<span>{x}</span>" for x in lines]
    if em_last:
        spans[-1] = f"<span><em>{lines[-1]}</em></span>"
    return "<br>".join(spans)


def shot_src(lang, name):
    """その言語の画面の画像。まだ届いていなければ日本語の画像。"""
    own = f"/assets/guide/{lang}/{name}.webp"
    return own if lang != "ja" and (OUT / own.lstrip("/")).exists() else f"/assets/guide/{name}.webp"


def phone(lang, name, text, tape="tape-pink", cls="", eager=False, wait=""):
    load_attr = 'fetchpriority="high"' if eager else 'loading="lazy"'
    ja_src = f"/assets/guide/{name}.webp"
    if lang == "ja":
        src, onerr = ja_src, "this.closest('figure').classList.add('todo')"
    else:  # その言語の画像が届くまでは、日本語の画像で仮に組む
        src = f"/assets/guide/{lang}/{name}.webp"
        onerr = f"if(this.dataset.f){{this.closest('figure').classList.add('todo')}}else{{this.dataset.f=1;this.src='{ja_src}'}}"
    return (f'<figure class="phone {tape}{" " + cls if cls else ""}"><span class="screen" data-wait="{esc(wait)}">'
            f'<img src="{src}" alt="{esc(text)}" width="780" height="1696" {load_attr} decoding="async" '
            f'onerror="{onerr}"></span>'
            f'<figcaption>{rich(text, lang)}</figcaption></figure>')


def sticker(name, cls, w, h, shine=0):
    return (f'<img class="sticker {cls}" data-shine="{shine}" src="/assets/img/sticker-{name}.webp" alt="" '
            f'width="{w}" height="{h}" loading="lazy" decoding="async">')


def head(lang, C, title, desc, path, og_type="website", jsonld=None, index=True, shine=False, alternates=True):
    cfg = LANGS[lang]
    here = BASE + url(lang, path)
    ld = "".join('<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False, separators=(",", ":"))
                 + "</script>\n" for b in jsonld or [])
    canon = f'<link rel="canonical" href="{here}">' if index else '<meta name="robots" content="noindex">'
    alt = ""
    if alternates and index and len(LANGS) > 1:
        alt = "".join(f'<link rel="alternate" hreflang="{LANGS[l]["html"]}" href="{BASE}{url(l, path)}">\n' for l in LANGS)
        alt += f'<link rel="alternate" hreflang="x-default" href="{BASE}{url(XDEFAULT, path)}">\n'
    og_alt = "".join(f'<meta property="og:locale:alternate" content="{LANGS[l]["og"]}">\n' for l in LANGS if l != lang)
    extra = '<script src="/assets/shine.js" defer></script>\n' if shine else ""
    return f"""<!DOCTYPE html>
<html lang="{cfg['html']}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{canon}
{alt}<meta name="apple-itunes-app" content="app-id={APP_ID}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f9f4ea" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#29211f" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.png" type="image/png" sizes="96x96">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="bunlog">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{here}">
<meta property="og:image" content="{og_image(lang)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(' '.join(CAPTIONS[lang]['hero'].split()))}">
<meta property="og:locale" content="{cfg['og']}">
{og_alt}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{og_image(lang)}">
<link rel="stylesheet" href="/assets/site.css">
<script src="/assets/site.js" defer></script>
{extra}{ld}</head>
<body>
<div class="wrap">
"""


def og_image(lang):
    """共有時の画像。言語ごとに1枚（_build/og.py が作る）。"""
    return f"{BASE}/assets/img/og-{lang}.jpg"


def store(lang):
    return STORE.get(lang, STORE_ANY)


def header(lang, C, current=""):
    cur = ' aria-current="page"' if current == "guide" else ""
    return f"""<header class="site-header">
  <a class="brand" href="{url(lang, '/')}" aria-label="bunlog"><img src="/assets/img/mascot.webp" alt="" width="40" height="40"><span>bunlog</span></a>
  <nav class="site-nav">
    <a href="{url(lang, '/guide/')}"{cur}>{esc(C['nav_guide'])}</a>
    <a class="pill" href="{store(lang)}">App Store</a>
  </nav>
</header>
"""


def footer(lang, C, path):
    langs = "\n".join(
        f'    <a href="{url(l, path)}" lang="{LANGS[l]["html"]}" hreflang="{LANGS[l]["html"]}"'
        f'{" aria-current=" + chr(34) + "true" + chr(34) if l == lang else ""}>{LANGS[l]["name"]}</a>' for l in LANGS)
    switch = f'  <nav class="langs" aria-label="{esc(C["lang_label"])}">\n{langs}\n  </nav>\n' if len(LANGS) > 1 else ""
    return f"""<footer class="site-footer">
  <a href="{url(lang, '/')}" aria-label="bunlog"><img class="mascot" src="/assets/img/mascot.webp" alt="" width="62" height="62" loading="lazy"></a>
  <nav>
    <a href="{url(lang, '/guide/')}">{esc(C['foot_guide'])}</a>
    <a href="{url(lang, '/privacy-policy/')}">{esc(C['foot_privacy'])}</a>
    <a href="https://www.instagram.com/thinkpink_stationery/" rel="noopener">Instagram</a>
  </nav>
{switch}  <p>© 2026 Think Pink (Japan). All rights reserved.</p>
</footer>
</div>
</body>
</html>
"""


def cta(lang, C):
    return (f'<p class="cta"><a class="button" href="{store(lang)}">{esc(C["cta_button"])}</a>'
            f'<span class="cta-note">{esc(C["cta_note"])}</span></p>')


def write(lang, path, text):
    full = url(lang, path)
    f = OUT / full.strip("/") / "index.html" if full != "/" else OUT / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def toc(lang, G):
    rows = "\n".join(
        f'    <li><a href="{url(lang, f"/guide/{slug}/")}"><strong>{esc(G[slug]["title"])}</strong>'
        f'<span>{esc(G[slug]["summary"])}</span></a></li>' for slug in GUIDES)
    return f'<div class="note-paper tape-sage" data-reveal>\n  <ol class="toc-list">\n{rows}\n  </ol>\n</div>'


def top_page(lang, C, T, G):
    w = C["shot_wait"]
    cap = CAPTIONS[lang]
    app_ld = {
        "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "bunlog",
        "description": T["description"], "url": BASE + url(lang, "/"), "image": og_image(lang),
        "screenshot": [BASE + shot_src(lang, n) for n in ("home", "items", "deco")],
        "operatingSystem": "iOS 26, iPadOS 26", "applicationCategory": "LifestyleApplication",
        "inLanguage": ["ja", "en", "ko", "zh-Hans", "zh-Hant"], "installUrl": store(lang),
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
        "publisher": {"@type": "Organization", "name": "Think Pink (Japan)"},
    }
    checks = "\n".join(f"        <li>{rich(x, lang)}</li>" for x in T["pro_checks"])
    memo = "<br>".join(esc(x) for x in cap["items_note"].split("\n"))
    r = lambda k: rich(T[k], lang)  # noqa: E731
    e = lambda k: esc(T[k])  # noqa: E731
    g = lambda slug: url(lang, f"/guide/{slug}/")  # noqa: E731
    origin = f'\n    <p class="origin">{rich(T["origin"], lang)}</p>' if T.get("origin") else ""
    return head(lang, C, T["title"], T["description"], "/", jsonld=[app_ld], shine=True) + header(lang, C) + f"""<main>
<section class="hero">
  <div class="hero-copy">
    <p class="eyebrow">{e('eyebrow')}</p>
    <h1>{heading(head_lines(lang, 'hero'), em_last=True)}</h1>
    <p class="hero-lead">{r('hero_lead')}</p>{origin}
    {cta(lang, C)}
  </div>
  <div class="hero-art">
    {phone(lang, "home", T['hero_alt'], "tape-pink", eager=True, wait=w)}
    {sticker("dog", "s1", 340, 273, 0)}
    {sticker("tape", "s2", 300, 284, 1)}
    {sticker("pudding", "s3", 320, 198, 2)}
  </div>
</section>

<section class="feature" data-reveal>
  <div class="feature-copy">
    <img class="icon" src="/assets/img/icon-items.webp" alt="" width="220" height="148" loading="lazy">
    <h2>{heading(head_lines(lang, 'items'))}</h2>
    <p>{r('items_body')}</p>
    <p class="go"><a href="{g('first-item')}">{e('items_link')}</a></p>
  </div>
  <div class="feature-art duo">
    {phone(lang, "items", T['items_alt1'], "tape-cream", "back", wait=w)}
    {phone(lang, "items-wish", T['items_alt2'], "tape-pink", "front crop", wait=w)}
    <p class="memo">{memo}</p>
  </div>
</section>

<section class="feature flip" data-reveal>
  <div class="feature-copy">
    <img class="icon" src="/assets/img/icon-deco.webp" alt="" width="220" height="215" loading="lazy">
    <h2>{heading(head_lines(lang, 'deco', T['deco_h2']))}</h2>
    <p>{r('deco_body')}</p>
    <p class="go"><a href="{g('deco')}">{e('deco_link')}</a></p>
  </div>
  <div class="feature-art duo">
    {phone(lang, "deco", T['deco_alt1'], "tape-sage", "back", wait=w)}
    {phone(lang, "deco-detail", T['deco_alt2'], "tape-cream", "front crop", wait=w)}
  </div>
</section>

<section class="feature" data-reveal>
  <div class="feature-copy">
    <img class="icon" src="/assets/img/icon-money.webp" alt="" width="185" height="220" loading="lazy">
    <h2>{heading(head_lines(lang, 'money', T['money_h2']))}</h2>
    <p>{r('money_body')}</p>
    <p class="go"><a href="{g('purchases')}">{e('money_link')}</a></p>
  </div>
  <div class="feature-art solo">
    {phone(lang, "money-year", T['money_alt'], "tape-pink", wait=w)}
  </div>
</section>

<section class="more-features" data-reveal>
  <h2 class="section-title">{e('more_title')}</h2>
  <ul class="stickies">
    <li>
      <h3>{e('more1_h')}</h3>
      <p>{r('more1_p')}</p>
      <a href="{g('share-sheet')}">{e('more1_link')}</a>
    </li>
    <li>
      <h3>{e('more2_h')}</h3>
      <p>{r('more2_p')}</p>
      <a href="{g('icloud')}">{e('more2_link')}</a>
    </li>
    <li>
      <h3>{e('more3_h')}</h3>
      <p>{r('more3_p')}</p>
      <a href="{g('colors')}">{e('more3_link')}</a>
    </li>
  </ul>
</section>

<section class="pro" data-reveal>
  <div class="sheet tape-cream">
    <div class="pro-art">
      {phone(lang, "pro", T['pro_alt'], "tape-sage", wait=w)}
      {sticker("postcard", "s1", 184, 260, 1)}
      {sticker("badge", "s2", 227, 260, 0)}
    </div>
    <div class="pro-copy">
      <h2>{heading(head_lines(lang, 'pro'))}</h2>
      <ul class="checks">
{checks}
      </ul>
      <p class="fine">{r('pro_fine')}</p>
      <p class="go"><a href="{g('pro')}">{e('pro_link')}</a></p>
    </div>
  </div>
</section>

<section class="toc" id="guide">
  <h2 class="section-title">{e('toc_title')}</h2>
  <p class="section-sub">{e('toc_sub')}</p>
  {toc(lang, G)}
</section>

<section class="support" id="support" data-reveal>
  <dl class="facts">
    <div><dt>{e('fact_policy')}</dt><dd><a href="{url(lang, '/privacy-policy/')}">{esc(T['fact_privacy'])}</a></dd></div>
    <div><dt>{e('fact_env')}</dt><dd>{e('fact_env_v')}</dd></div>
    <div><dt>{e('fact_lang')}</dt><dd>{e('fact_lang_v')}</dd></div>
  </dl>
</section>
</main>
""" + footer(lang, C, "/")


def shots(lang, C, slug, D):
    rows = [phone(lang, n, D["cap_" + n], TAPES[k % 3], wait=C["shot_wait"]) for k, (n, _) in enumerate(SHOTS[slug])]
    lead = max(1, (30 - (7 * len(rows) - 1)) // 2)  # 帯は30目。画面は6目・間1目。左の空きは目の整数
    return (f'<div class="shots" style="--lead:{lead}" tabindex="0" role="group" aria-label="{esc(C["shots_label"])}">\n'
            + "\n".join("  " + x for x in rows) + "\n</div>")


def guide_body(lang, C, slug, D):
    r = lambda s: rich(s, lang)  # noqa: E731
    out = []
    for slot in PAGES[slug]["body"]:
        sid = slot[0]
        if sid == "shots":
            out.append(shots(lang, C, slug, D))
        elif sid.startswith("h2_"):
            out.append(f"\n<h2>{esc(D[sid])}</h2>")
        elif sid.startswith("p_"):
            out.append(f"<p>{r(D[sid])}</p>")
        elif sid == "steps" or sid.endswith("_steps"):
            items = [r(x) for x in D[sid]]
            if slug == "share-sheet":  # 手順2の下に補足を置く
                items[1] += "\n    <ul>\n" + "\n".join(f"      <li>{r(x)}</li>" for x in D["step2_sub"]) + "\n    </ul>\n  "
            out.append('<ol class="steps">\n' + "\n".join(f"  <li>{x}</li>" for x in items) + "\n</ol>")
        elif sid == "step2_sub" or sid in ("th_what", "td", "th_pro", "rows", "td_free_limit", "td_pro_limit"):
            continue
        elif sid == "th_state":
            rows = "\n".join(f'    <tr><th scope="row">{name}</th><td>{r(x)}</td></tr>'
                             for name, x in zip(["Owned", "Wish", "Archive"], D["td"]))
            out.append(f'<table>\n  <thead><tr><th scope="col">{esc(D["th_state"])}</th><th scope="col">{esc(D["th_what"])}</th></tr></thead>\n'
                       f"  <tbody>\n{rows}\n  </tbody>\n</table>")
        elif sid == "th_free":
            rows = [f'    <tr><th scope="row">{r(D["rows"][0])}</th><td>{r(D["td_free_limit"])}</td><td>{r(D["td_pro_limit"])}</td></tr>']
            rows += [f'    <tr><th scope="row">{r(x)}</th><td>—</td><td class="yes">○</td></tr>' for x in D["rows"][1:]]
            out.append(f'<table>\n  <thead><tr><th scope="col"></th><th scope="col">{esc(D["th_free"])}</th><th scope="col">{esc(D["th_pro"])}</th></tr></thead>\n'
                       "  <tbody>\n" + "\n".join(rows) + "\n  </tbody>\n</table>")
        else:
            out.append("<ul>\n" + "\n".join(f"  <li>{r(x)}</li>" for x in D[sid]) + "\n</ul>")
    return "\n".join(out)


def guide_page(lang, C, G, i, slug):
    D = G[slug]
    path = f"/guide/{slug}/"
    crumbs = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "bunlog", "item": BASE + url(lang, "/")},
            {"@type": "ListItem", "position": 2, "name": C["crumb_guide"], "item": BASE + url(lang, "/guide/")},
            {"@type": "ListItem", "position": 3, "name": D["title"], "item": BASE + url(lang, path)},
        ],
    }
    others = "\n".join(f'    <li><a href="{url(lang, f"/guide/{s}/")}">{esc(G[s]["title"])}</a></li>' for s in GUIDES if s != slug)
    title = f'{D["title"]}{SEP[lang]}bunlog {C["crumb_guide"]}'
    return head(lang, C, title, DESC[lang].get(slug, D["summary"]), path, og_type="article", jsonld=[crumbs]) + header(lang, C, "guide") + f"""<main class="guide">
<nav class="crumbs"><a href="{url(lang, '/')}">bunlog</a> ／ <a href="{url(lang, '/guide/')}">{esc(C['crumb_guide'])}</a></nav>
<article class="sheet {TAPES[i % 3]}">
<div class="guide-head"><span class="num" aria-hidden="true">{i + 1:02d}</span><h1>{esc(D['title'])}</h1></div>
<p class="lead">{rich(D['summary'], lang)}</p>
{guide_body(lang, C, slug, D)}
</article>

<section class="next">
  <h2>{esc(C['other_guides'])}</h2>
  <ul class="chips">
{others}
  </ul>
</section>
<div class="guide-cta">{cta(lang, C)}</div>
</main>
""" + footer(lang, C, path)


def policy_page(lang, C):
    """日本語は原文（policy/ja.html）をそのまま組む。ほかの言語は agy の訳をそのまま組む。"""
    P = policy.load(lang)
    secs = policy.source() if lang == "ja" else [P[str(i)] for i in range(len(policy.source()))]
    h1, intro = secs[0].split("</h1>", 1)
    h1 += "</h1>"
    name = re.sub(r"<[^>]+>", "", h1).strip()
    title = "プライバシーポリシー | bunlog" if lang == "ja" else f"{name}{SEP[lang]}bunlog"
    notice = ""
    if lang != "ja":
        n = re.sub(r"\[([^\]]+)\]\(ja\)", r'<a href="/privacy-policy/" lang="ja" hreflang="ja">\1</a>', html.escape(P["notice"], quote=False))
        notice = f'<p class="notice">{n}</p>\n'
    heads = [re.sub(r"<[^>]+>", "", x.split("</h2>")[0]).strip() for x in secs[1:12]]
    toc_rows = "\n".join(f'    <li><a href="#s{i + 1}">{t}</a></li>' for i, t in enumerate(heads))
    body = "\n\n".join(x.replace("<h2>", f'<h2 id="s{i + 1}">', 1) for i, x in enumerate(secs[1:12]))
    path = "/privacy-policy/"
    return head(lang, C, title, DESC[lang].get("privacy-policy", P["desc"]), path, og_type="article") + header(lang, C) + f"""<main class="guide policy">
<nav class="crumbs"><a href="{url(lang, '/')}">bunlog</a></nav>
<article class="sheet tape-pink">
{h1}
{notice}{intro.strip()}

<nav class="policy-toc" aria-label="{esc(P['toc_label'])}">
  <p>{esc(P['toc_label'])}</p>
  <ul>
{toc_rows}
  </ul>
</nav>

{body}

{secs[12]}
</article>
</main>
""" + footer(lang, C, path)


# 文言が全ページそろった言語だけを書き出す（hreflang・言語の切り替え・sitemap も、そろった言語だけ）
ALL = dict(LANGS)
for _l in list(LANGS):
    _p = policy.load(_l)
    if not all((HERE / "content" / _l / f"{p}.json").exists() for p in PAGES) or _p is None or policy.problems(_l, _p):
        print("skip", _l, "（文言がそろっていない）")
        del LANGS[_l]
if XDEFAULT not in LANGS:
    XDEFAULT = "ja"

paths = []
for lang in LANGS:
    C = load(lang, "common")
    T = load(lang, "top")
    G = {slug: load(lang, slug) for slug in GUIDES}
    write(lang, "/", top_page(lang, C, T, G))
    for i, slug in enumerate(GUIDES):
        write(lang, f"/guide/{slug}/", guide_page(lang, C, G, i, slug))
    write(lang, "/guide/", head(lang, C, C["index_title"], DESC[lang].get("index", C["index_desc"]), "/guide/") + header(lang, C, "guide") + f"""<main class="guide guide-index">
<h1>{esc(C['index_h1'])}</h1>
<p class="lead">{esc(C['index_lead'])}</p>
{toc(lang, G)}
</main>
""" + footer(lang, C, "/guide/"))
    write(lang, "/privacy-policy/", policy_page(lang, C))
    paths += [url(lang, p) for p in ["/", "/guide/"] + [f"/guide/{s}/" for s in GUIDES] + ["/privacy-policy/"]]
    if lang == "ja":  # 404 は GitHub Pages が1枚しか使わないので日本語だけ
        (OUT / "404.html").write_text(
            head(lang, C, C["nf_title"], C["nf_h1"], "/404.html", index=False)
            + header(lang, C) + f"""<main class="lost">
<img src="/assets/img/mascot.webp" alt="" width="150" height="150">
<h1>{esc(C['nf_h1'])}</h1>
<p class="memo">{esc(C['nf_memo'])}</p>
<p>{rich(C['nf_text'], lang)}</p>
</main>
""" + footer(lang, C, "/"), encoding="utf-8")

sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for p in paths:
    sm += f"  <url><loc>{BASE}{p}</loc><lastmod>{TODAY}</lastmod></url>\n"
sm += "</urlset>\n"
(OUT / "sitemap.xml").write_text(sm, encoding="utf-8")
(OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
print("ok", len(paths), "urls")
