"""Draws docs/speed.svg from the logs in docs/evidence: final comparison and cold start."""
import re; from common import *
runs = os.path.join(ROOT, "docs", "evidence"); last = lambda k: open(os.path.join(runs, k + ".txt"), encoding="utf-8").read()
num = lambda s: float(s.replace(",", "")); warm = {m[0]: num(m[1]) for m in re.findall(r"^\| (Blood, default threads|PaddleOCR.*?) \| ([\d,]+) \(", last("speed"), re.M)}
cold = {m[0]: num(m[1]) for m in re.findall(r"^\| print-en \| (.*?) \| ([\d,]+) \(", last("cold-start-and-memory"), re.M)}
panels = [("Reading 21 images, models already loaded", [("Hemoglyph", warm["Blood, default threads"])] + [(n, warm[k]) for n, k in (("PaddleOCR, fastest settings found", "PaddleOCR, ONNX Runtime, 6 threads, batch 1 (its best)"), ("PaddleOCR, ONNX Runtime", "PaddleOCR, ONNX Runtime, default"), ("PaddleOCR, default", "PaddleOCR, PaddlePaddle, default"))]),
    ("Launching the program and reading one simple page", [("Hemoglyph", cold["Blood"]), ("PaddleOCR, ONNX Runtime", cold["PaddleOCR, ONNX Runtime"]), ("PaddleOCR, default", cold["PaddleOCR, PaddlePaddle"])])]
W, X, FULL = 760, 250, 430; y = 34; o = []; t = lambda x, y, s, c="#191919", size=13, a="start", w=400: o.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{w}" text-anchor="{a}">{s}</text>')
for title, rows in panels:
    t(24, y, title, size=15, w=600); t(24, y + 19, "Milliseconds, shorter is better", "#666666", 12); y += 36; top = max(v for _, v in rows)
    for n, v in rows:
        w = max(v / top * FULL, 2); r = min(4, w / 2); t(X - 12, y + 15, n, a="end")
        o.append(f'<path d="M{X} {y}h{w - r:.1f}q{r} 0 {r} {r}v{22 - 2 * r}q0 {r} -{r} {r}h-{w - r:.1f}z" fill="{"#257de0" if n == "Hemoglyph" else "#b5b5b5"}"/>'); t(round(X + w + 8, 1), y + 15, f"{v:,.0f}"); y += 30
    o.append(f'<path d="M{X} {y - 30 * len(rows) - 4}V{y - 4}" stroke="#666666" stroke-width="1"/>'); y += 34
label = "; ".join(f"{a}: " + ", ".join(f"{n} {v:,.0f} ms" for n, v in b) for a, b in panels)
open(os.path.join(ROOT, "docs", "speed.svg"), "w", encoding="utf-8", newline="\n").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {y - 20}" width="{W}" height="{y - 20}" role="img" aria-label="{label}" font-family="Segoe UI, Helvetica, Arial, sans-serif"><rect width="100%" height="100%" fill="#ffffff"/>{"".join(o)}</svg>\n')
print(label)
