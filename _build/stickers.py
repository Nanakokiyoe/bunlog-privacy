"""シール画像を、エフェクトなしの切り抜きから作り直す。

きらめきは assets/shine.js が描く。画像にエフェクトが焼き込まれていると二重にかかるので、
元にするのは素の切り抜き（アプリのリポジトリの ScreenshotData/cutouts）だけ。

  python3 _build/stickers.py <ScreenshotData/cutouts のパス>
"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
SOURCES = {"dog": "item4-1", "tape": "item11-1", "pudding": "item8-1", "postcard": "item9-1", "badge": "item6-1"}
RIM = 0.038  # 白フチの太さ（長辺に対する割合）。shine.js の rimMask と同じ値


def make(name, src, cutouts):
    out = OUT / f"sticker-{name}.webp"
    W, H = Image.open(out).size  # 置き場所の寸法は変えない
    cut = Image.open(cutouts / f"{src}.png").convert("RGBA")
    cut = cut.crop(cut.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    r = max(2, round(max(W, H) * RIM))
    k = min((W - 2 * r - 2) / cut.width, (H - 2 * r - 2) / cut.height)
    cut = cut.resize((max(1, round(cut.width * k)), max(1, round(cut.height * k))), Image.LANCZOS)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(cut, ((W - cut.width) // 2, (H - cut.height) // 2))
    # フチ: 形を r だけ太らせて白で塗る
    alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(r * 0.75))
    alpha = alpha.point(lambda a: max(0, min(255, int((a - 18) * 12))))
    rim = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    rim.putalpha(alpha)
    result = Image.alpha_composite(rim, layer)
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        result.save(tmp.name)
        subprocess.run(["cwebp", "-quiet", "-q", "90", "-alpha_q", "100", tmp.name, "-o", str(out)], check=True)
    print(name, W, H)


if __name__ == "__main__":
    cutouts = Path(sys.argv[1])
    for name, src in SOURCES.items():
        make(name, src, cutouts)
