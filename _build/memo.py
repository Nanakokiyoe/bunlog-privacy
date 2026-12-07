"""付箋（リースの楕円）の画像を作る。

  python3 _build/memo.py <元の絵（白地に楕円の紙が1枚）>

- 楕円の外側を透明にする
- 絵柄を少し縮めて、縁との間に余白をとる
- 紙の細かい凹凸を足す
"""
import random, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "memo-wreath.webp"
W = 720
ART_SCALE = 0.93   # 絵柄の大きさ（紙に対する割合）。小さいほど縁の余白が広い
PAPER = (253, 249, 240)


def ellipse_mask(size, inset, blur=0.0, ss=4):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).ellipse([inset * ss, inset * ss, (w - inset) * ss - 1, (h - inset) * ss - 1], fill=255)
    m = m.resize(size, Image.LANCZOS)
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


def noise(size, grain, sigma):
    w, h = size
    n = Image.effect_noise((max(1, w // grain), max(1, h // grain)), sigma)
    return n.resize(size, Image.BICUBIC)


def main(src):
    random.seed(7)
    im = Image.open(src).convert("RGB")
    r, _, b = im.split()
    box = ImageChops.subtract(r, b).filter(ImageFilter.MedianFilter(9)).point(lambda v: 255 if v > 5 else 0).getbbox()
    art = im.crop(box)
    H = round(art.height * W / art.width)
    paper = Image.new("RGB", (W, H), PAPER)
    small = art.resize((round(W * ART_SCALE), round(H * ART_SCALE)), Image.LANCZOS)
    # 縮めた絵の縁は紙の色へなじませる
    paper.paste(small, ((W - small.width) // 2, (H - small.height) // 2), ellipse_mask(small.size, 6, blur=5))
    # 紙の凹凸: 粗い粒と細かい粒を重ねる
    for grain, sigma in ((3, 3.5), (1, 3)):
        n = noise((W, H), grain, sigma)
        paper = ImageChops.add(paper, Image.merge("RGB", (n, n, n)), 1, -131)  # 白飛びしないよう、わずかに暗い側へ寄せる
    out = paper.convert("RGBA")
    out.putalpha(ellipse_mask((W, H), 1))
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        out.save(tmp.name)
        subprocess.run(["cwebp", "-quiet", "-q", "90", "-alpha_q", "100", tmp.name, "-o", str(OUT)], check=True)
    print(OUT, out.size, OUT.stat().st_size)
    return out


if __name__ == "__main__":
    out = main(sys.argv[1])
    if len(sys.argv) > 2:
        bg = Image.new("RGBA", out.size, (246, 240, 228, 255)); bg.alpha_composite(out); bg.convert("RGB").save(sys.argv[2])
