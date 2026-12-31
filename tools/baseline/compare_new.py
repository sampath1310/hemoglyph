"""Compares the Blood tool with PaddleOCR on generated images: compare_new.py SEED COUNT [OUT.json]

Half are rendered text with random fonts, sizes, angles, colours and noise. Half are random crops,
scalings and rotations of the reference photos. The same seed gives the same images."""
import sys, json, subprocess, tempfile, random, time, difflib; sys.stdout.reconfigure(encoding="utf-8")
from common import *
import cv2
from PIL import Image, ImageDraw, ImageFont
seed, count = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed); nr = np.random.default_rng(seed)
F = [f for f in ("arial.ttf times.ttf cour.ttf georgia.ttf verdana.ttf calibri.ttf consola.ttf segoeui.ttf comic.ttf impact.ttf msyh.ttc simsun.ttc simhei.ttf msgothic.ttc".split()) if os.path.exists("C:/Windows/Fonts/" + f)]
WORDS = "invoice total amount due receipt street number quality blood language reader January 2026 $49.99 3,141 (draft) e-mail user@example.org http://example.com/a?b=1 QTY #42 50% A/B it's \"quoted\" Zürich naïve".split()
ZH = "发票总额收据街道号码质量语言一月您好世界中文识别测试图像文字开放时间北京上海请保留此据"
def words(n, font): return "".join(r.choice(ZH) for _ in range(n * 2)) if font.startswith(("msyh", "sim", "msg")) and r.random() < .6 else " ".join(r.choice(WORDS) for _ in range(n))
def rendered():
    w, h = r.choice([(r.randint(20, 90), r.randint(12, 60)), (r.randint(100, 700), r.randint(40, 500)), (r.randint(700, 1900), r.randint(300, 1300))])
    bg = tuple(r.randint(0, 255) for _ in range(3)); fg = tuple((c + r.randint(90, 165)) % 256 for c in bg); im = Image.new("RGB", (w, h), bg); y = r.randint(0, 12)
    while y < h - 8:
        size = r.randint(9, max(10, min(70, h // 2))); f = r.choice(F); font = ImageFont.truetype("C:/Windows/Fonts/" + f, size)
        ImageDraw.Draw(im).text((r.randint(0, max(1, w // 6)), y), words(r.randint(1, 9), f), fg, font); y += int(size * r.uniform(1.1, 3))
    a = np.array(im)[:, :, ::-1].copy()
    if r.random() < .5: a = turned(a, r.choice([r.uniform(-8, 8), r.uniform(-45, 45), 90]), bg[::-1])
    return a
def turned(a, angle, border):
    h, w = a.shape[:2]; return cv2.warpAffine(a, cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1), (w, h), borderValue=border)
PHOTOS = [cv2.imread(p) for p in image_paths() if stem(p).startswith(("photo", "general"))]
def changed():
    a = r.choice(PHOTOS); h, w = a.shape[:2]; cw, ch = int(w * r.uniform(.3, 1)), int(h * r.uniform(.3, 1)); x, y = r.randint(0, w - cw), r.randint(0, h - ch); a = a[y:y + ch, x:x + cw]
    s = r.uniform(.4, 1.6) if ch * cw < 1.5e6 else r.uniform(.4, 1); a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return turned(a, r.uniform(-20, 20), (0, 0, 0)) if r.random() < .4 else a
def noisy(a):
    if r.random() < .3: a = np.clip(a + nr.normal(0, r.uniform(2, 25), a.shape), 0, 255).astype(np.uint8)
    if r.random() < .2: a = cv2.GaussianBlur(a, (3, 3), 0)
    return a
folder = tempfile.mkdtemp(prefix="hemoglyph-new-"); paths = []
for i in range(count): p = os.path.join(folder, f"{i:04}.png"); cv2.imwrite(p, noisy(rendered() if i % 2 == 0 else changed())); paths.append(p)
t = time.perf_counter(); mine = []
# Windows limits the length of a command, so 100 images at a time.
for i in range(0, count, 100): mine += json.loads(subprocess.run([os.path.join(ROOT, "hemoglyph.exe"), "read", "--json", "--model", MODEL, *paths[i:i + 100]], capture_output=True, check=True).stdout.decode("utf-8"))["images"]
t_mine = time.perf_counter() - t
ocr = paddle_ocr(batch=1, engine="onnxruntime"); t = time.perf_counter()
lines = same = boxes_differ = images_same = exact = 0; worst_score = 0.0; notes = []; theirs_all = []
for p, m in zip(paths, mine):
    q = ocr.predict(p)[0]; theirs = [(t, float(s), np.array(b).astype(int).tolist()) for t, s, b in zip(q["rec_texts"], q["rec_scores"], q["rec_polys"])]; got = m["lines"]
    lines += len(theirs); ok = len(theirs) == len(got)
    if not ok:
        blocks = difflib.SequenceMatcher(None, [g["text"] for g in got], [w[0] for w in theirs], False).get_matching_blocks(); same += sum(b.size for b in blocks); boxes_differ += 1
        notes.append(f"{stem(p)}: {len(got)} lines instead of {len(theirs)}, {sum(b.size for b in blocks)} of them the same"); continue
    off = max([abs(a - b) for g, w in zip(got, theirs) for c, d in zip(g["box"], w[2]) for a, b in zip(c, d)], default=0); boxes_differ += off > 0
    if off: notes.append(f"{stem(p)}: corners off by up to {off}")
    good = 0
    for g, w in zip(got, theirs):
        if g["text"] == w[0]: good += 1; worst_score = max(worst_score, abs(g["score"] - w[1]))
        else: notes.append(f"{stem(p)}: {g['text']!r} instead of {w[0]!r} (scores {g['score']:.4f}, {w[1]:.4f})")
    same += good; images_same += good == len(theirs) and off == 0
t_theirs = time.perf_counter() - t
print("\n".join(notes)); print(f"seed {seed}: {count} images, {lines} lines"); print(f"same text: {same} of {lines} lines"); print(f"images with different boxes: {boxes_differ}"); print(f"images identical in every way: {images_same} of {count}")
print(f"largest score difference: {worst_score:.6f}"); print(f"time, loading included for the Blood tool only: {t_mine:.1f} s and {t_theirs:.1f} s"); print("images are in", folder)
