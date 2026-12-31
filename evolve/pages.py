"""Draws pages of text and remembers what they say, so that reading can be scored against the truth.
The same seed gives the same pages on the same computer. Needs numpy, Pillow and the Windows fonts."""
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
FONTS = "C:/Windows/Fonts/"
LATIN = "arial.ttf times.ttf cour.ttf georgia.ttf verdana.ttf calibri.ttf consola.ttf segoeui.ttf tahoma.ttf trebuc.ttf".split()
KINDS = {
    "English": (LATIN, "invoice total amount due receipt street number quality language reader January quarterly report the of and please keep this copy for your records customer order shipped between north south window account balance returned within thirty days thank you".split()),
    "European": (LATIN, "Straße Größe über Käufer façade déjà reçu élève señor mañana año corazón São não coração città perché così smörgås ångström København Zürich naïve crème Noël".split()),
    "Chinese": (["msyh.ttc", "simsun.ttc", "simhei.ttf"], "发票 总额 收据 街道 号码 质量 语言 您好 世界 中文 识别 测试 图像 文字 开放 时间 北京 上海 请保留 此凭证 服务 客户 订单 地址 电话 公司 有限 日期 金额 合计".split()),
    "Japanese": (["msgothic.ttc", "meiryo.ttc", "YuGothM.ttc"], "領収書 合計 金額 日付 住所 電話番号 営業時間 こちら ください ありがとう ございます お客様 注文 東京都 大阪 株式会社 サービス カード ポイント レシート 消費税 毎日 新しい 読む".split())}
def extra(r): return r.choice([f"{r.randint(1, 9999):,}.{r.randint(0, 99):02}", f"${r.randint(1, 999)}.{r.randint(0, 99):02}", f"{r.randint(1, 28):02}/{r.randint(1, 12):02}/20{r.randint(10, 29)}", f"No.{r.randint(1000, 99999)}", f"{r.randint(1, 100)}%", f"+{r.randint(10, 99)} {r.randint(100, 999)} {r.randint(1000, 9999)}", f"info{r.randint(1, 99)}@example.org"])
def make(seed, count, folder):
    """Writes the pages. Returns a list of (file, kind, lines of true text)."""
    r, nr, out = random.Random(seed), np.random.default_rng(seed), []; names = list(KINDS)
    for i in range(count):
        kind = names[i % len(names)]; fonts, words = KINDS[kind]; fonts = [f for f in fonts if os.path.exists(FONTS + f)]
        if not fonts: raise SystemExit(f"no font for {kind} in {FONTS}")
        size = r.randint(13, 44); font = ImageFont.truetype(FONTS + r.choice(fonts), size); gap = "" if kind in ("Chinese", "Japanese") else " "; lines = []
        for _ in range(r.randint(1, 9)):
            parts = [r.choice(words) for _ in range(r.randint(2, 7))]
            if r.random() < .4: parts.insert(r.randint(0, len(parts)), " " * (gap == "") + extra(r) + " " * (gap == ""))
            lines.append(gap.join(parts).strip())
        step = int(size * r.uniform(1.6, 2.4)); w = int(max(font.getlength(l) for l in lines)) + 2 * size + 20; h = step * len(lines) + size + 10
        light = r.random() < .75; bg = [r.randint(200, 255) if light else r.randint(0, 60) for _ in range(3)]; fg = [r.randint(0, 110) if light else r.randint(170, 255) for _ in range(3)]
        im = Image.new("RGB", (w, h), tuple(bg)); d = ImageDraw.Draw(im)
        for n, l in enumerate(lines): d.text((size, size // 2 + n * step), l, tuple(fg), font)
        if r.random() < .4: im = im.rotate(r.uniform(-3, 3), Image.BICUBIC, True, fillcolor=tuple(bg))
        if r.random() < .4: im = im.filter(ImageFilter.GaussianBlur(r.uniform(.3, 1.1)))
        if r.random() < .4: im = Image.fromarray(np.clip(np.asarray(im) + nr.normal(0, r.uniform(3, 22), (im.height, im.width, 3)), 0, 255).astype(np.uint8))
        path = os.path.join(folder, f"{i:04}.png"); im.save(path, compress_level=1); out.append((path, kind, lines))
    return out
