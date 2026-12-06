"""共有時の画像（og:image）を言語ごとに作る。1200×630。方眼の紙、テープ、その言語の大見出しと画面。

  python3 _build/og.py            assets/img/og-<言語>.jpg を書き出す（Google Chrome と Pillow が要る）

大見出しは紹介画像の見出し（pages.py の CAPTIONS の hero）、上の小さな帯はトップの eyebrow（agy の文）。
"""
import html
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from pages import CAPTIONS, LANGS  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HEAD = {
    "ja": '"Yu Gothic", YuGothic, "Hiragino Sans", sans-serif',
    "en": '"Avenir Next", Avenir, "Helvetica Neue", sans-serif',
    "ko": '"Apple SD Gothic Neo", sans-serif',
    "zh-hans": '"PingFang SC", sans-serif',
    "zh-hant": '"PingFang TC", sans-serif',
}
SIZE = {"ja": 48, "en": 58, "ko": 58, "zh-hans": 66, "zh-hant": 66}


def shot(lang, name):
    f = ROOT / "assets/guide" / ("" if lang == "ja" else lang) / f"{name}.webp"
    return (f if f.exists() else ROOT / "assets/guide" / f"{name}.webp").as_uri()


def page(lang):
    l1, l2 = [html.escape(x) for x in CAPTIONS[lang]["hero"].split("\n")]
    eyebrow = html.escape(json.loads((HERE / "content" / lang / "top.json").read_text(encoding="utf-8"))["eyebrow"])
    img = (ROOT / "assets/img").as_uri()
    return f"""<!DOCTYPE html><html lang="{LANGS[lang]['html']}"><meta charset="UTF-8"><style>
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: 1200px; height: 630px; overflow: hidden; }}
body {{ --u: 30px; position: relative; color: #4b3a34; background-color: #f9f4ea;
  background-image: linear-gradient(rgba(138,143,153,.26) 1px, transparent 1px), linear-gradient(90deg, rgba(138,143,153,.26) 1px, transparent 1px);
  background-size: 30px 30px; font-family: {HEAD[lang]}; }}
.brand {{ position: absolute; left: 90px; top: 90px; display: flex; align-items: center; gap: 16px; height: 60px; }}
.brand img {{ width: 64px; height: 64px; }}
.brand span {{ font-family: "Avenir Next", Avenir, sans-serif; font-weight: 700; font-size: 40px; letter-spacing: .06em; }}
.eyebrow {{ position: absolute; left: 90px; top: 240px; height: 42px; line-height: 38px; padding: 0 22px; border: 2px solid #a4566c; border-radius: 999px;
  background: #fffdfb; color: #8c4259; font-weight: 700; font-size: 24px; letter-spacing: .08em; white-space: nowrap; }}
h1 {{ position: absolute; left: 90px; top: 315px; font-size: {SIZE[lang]}px; line-height: 90px; font-weight: 700; white-space: nowrap; letter-spacing: {'0' if lang in ('en', 'ko') else '.02em'}; }}
h1 em {{ font-style: normal; color: #a4566c; }}
.phone {{ position: absolute; width: 300px; height: 652px; padding: 8px; background: #fffdfb; border-radius: 34px;
  box-shadow: 0 14px 44px rgba(91,69,48,.26), 0 0 0 1px rgba(91,69,48,.06); }}
.phone img {{ display: block; width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 26px; }}
.phone::before {{ content: ""; position: absolute; z-index: 2; left: 50%; top: -13px; width: 132px; height: 28px; transform: translateX(-50%) rotate(-3deg);
  background: repeating-linear-gradient(135deg, var(--t1) 0 9px, var(--t2) 9px 18px); opacity: .92; box-shadow: 0 1px 3px rgba(91,69,48,.14); }}
.a {{ left: 780px; top: 60px; --t1: #e9b9c6; --t2: #f7dde4; }}
.b {{ left: 990px; top: 180px; --t1: #bfcdb4; --t2: #dce6d4; }}
.b::before {{ transform: translateX(-56%) rotate(3deg); }}
</style>
<div class="brand"><img src="{img}/mascot.webp" alt=""><span>bunlog</span></div>
<p class="eyebrow">{eyebrow}</p>
<h1>{l1}<br><em>{l2}</em></h1>
<div class="phone b"><img src="{shot(lang, 'items')}" alt=""></div>
<div class="phone a"><img src="{shot(lang, 'home')}" alt=""></div>
</html>"""


if __name__ == "__main__":
    for lang in LANGS:
        work = HERE / "log"  # 作業用（git には入れない）
        work.mkdir(exist_ok=True)
        if True:
            src, png = work / f"og-{lang}.html", work / f"og-{lang}.png"
            src.write_text(page(lang), encoding="utf-8")
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            "--window-size=1200,630", "--virtual-time-budget=3000", f"--screenshot={png}", src.as_uri()],
                           check=True, capture_output=True, timeout=120)
            im = Image.open(png).convert("RGB")
            assert im.size == (1200, 630), im.size
            out = ROOT / "assets/img" / f"og-{lang}.jpg"
            im.save(out, "JPEG", quality=86, optimize=True, progressive=True)
            print(out.name, out.stat().st_size)
