"""Creates the reference images in testdata/images/ as PNG, plus three JPEG copies.

Photos come from the PaddleOCR repository at a fixed commit. The rest are drawn here with
Windows fonts. The images are not committed; run this script to recreate them.
"""
import io, os, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SHA = "5cf92330404ea5860077b488557bdce2268e980e"
RAW = f"https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/{SHA}/"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "testdata", "images")
FONTS = r"C:\Windows\Fonts"
REPO = {
    "photo-en-1": "docs/images/en_1.png",
    "photo-en-2": "docs/images/en_2.png",
    "photo-en-3": "docs/images/en_3.png",
    "photo-zh-1": "docs/images/00006737.jpg",
    "photo-zh-2": "docs/images/PP-OCRv3-pic001.jpg",
    "photo-zh-3": "docs/images/PP-OCRv3-pic002.jpg",
    "photo-zh-4": "docs/images/PP-OCRv3-pic003.jpg",
    "photo-zh-5": "deploy/android_demo/app/src/main/assets/images/det_0.jpg",
    "photo-ja-1": "docs/images/japan_2.jpg",
    "general-1": "deploy/ios_demo/PaddleOCRDemo/Resources/SampleImages/general_ocr_002.jpg",
}
EN = ["The quick brown fox jumps over the lazy dog.", "Invoice No. 20418-B   Total: $1,284.50", "Please keep this receipt for your records.",
      "Contact: help@example.com", "Room 12, 3rd Floor, North Wing", "Open 9:00 - 17:30, Monday to Friday"]
ZH = ["\u6b22\u8fce\u4f7f\u7528\u6587\u5b57\u8bc6\u522b\u7cfb\u7edf", "\u8bf7\u5728\u6b64\u5904\u586b\u5199\u60a8\u7684\u59d3\u540d\u548c\u5730\u5740", "\u4eca\u5929\u5929\u6c14\u5f88\u597d\uff0c\u6211\u4eec\u53bb\u516c\u56ed\u6563\u6b65\u3002"]
JA = ["\u672c\u65e5\u306f\u6674\u5929\u306a\u308a", "\u99c5\u306e\u6539\u672d\u53e3\u3067\u5f85\u3061\u5408\u308f\u305b\u307e\u3057\u3087\u3046", "\u30b3\u30fc\u30d2\u30fc\u3092\u4e00\u676f\u304f\u3060\u3055\u3044"]

def font(name, size): return ImageFont.truetype(os.path.join(FONTS, name), size)

def page(lines, fnt, w, h, gap, fg=(20, 20, 20), bg=(255, 255, 255), x=40, y=40):
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im)
    for i, t in enumerate(lines): d.text((x, y + i * gap), t, font=fnt, fill=fg)
    return im

def drawn():
    yield "print-en", page(EN, font("arial.ttf", 30), 800, 420, 58)
    yield "print-en-serif-dense", page((EN * 5)[:26], font("times.ttf", 22), 900, 1000, 35)
    yield "print-zh", page(ZH, font("msyh.ttc", 36), 700, 300, 72)
    yield "print-ja", page(JA, font("msgothic.ttc", 36), 700, 300, 72)
    yield "slanted", page(EN[:4], font("arial.ttf", 34), 900, 420, 80).rotate(9, expand=True, resample=Image.BICUBIC, fillcolor=(255, 255, 255))
    yield "vertical", page(EN[:3], font("arial.ttf", 34), 760, 300, 80).rotate(90, expand=True)
    yield "low-contrast", page(EN[:4], font("arial.ttf", 32), 800, 360, 70, fg=(150, 150, 150), bg=(205, 205, 200))
    yield "dark-mode", page(EN[:4], font("consola.ttf", 28), 860, 340, 66, fg=(230, 230, 230), bg=(24, 26, 32))
    im = page(EN[:5], font("arial.ttf", 30), 800, 380, 62).filter(ImageFilter.GaussianBlur(1.2))
    noise = np.random.default_rng(7).normal(0, 9, (380, 800, 3))
    yield "blurred-noisy", Image.fromarray(np.clip(np.asarray(im) + noise, 0, 255).astype(np.uint8))
    yield "tiny", page(["OK 7"], font("arial.ttf", 14), 38, 22, 20, x=3, y=2)
    yield "blank", Image.new("RGB", (320, 240), (255, 255, 255))

def main():
    os.makedirs(OUT, exist_ok=True); images = {}
    for name, path in REPO.items():
        with urllib.request.urlopen(RAW + path, timeout=30) as r: images[name] = Image.open(io.BytesIO(r.read())).convert("RGB")
    images.update(drawn())
    for name, im in sorted(images.items()):
        im.save(os.path.join(OUT, name + ".png")); print(f"{name:24} {im.width}x{im.height}")
    for name in ("print-en", "photo-zh-1", "general-1"):
        images[name].save(os.path.join(OUT, name + ".jpg"), quality=92)
main()
