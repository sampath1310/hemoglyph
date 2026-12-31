"""Scores Hemoglyph and PaddleOCR on drawn pages whose true text is known: truth.py SEED COUNT"""
import sys, tempfile, shutil, json, subprocess; sys.stdout.reconfigure(encoding="utf-8")
from common import *
sys.path.insert(0, os.path.join(ROOT, "evolve")); import evolve, pages
folder = tempfile.mkdtemp(prefix="hemoglyph-truth-"); made = pages.make(int(sys.argv[1]), int(sys.argv[2]), folder); mine = []; paths = [m[0] for m in made]
for i in range(0, len(paths), 100): mine += json.loads(subprocess.run([os.path.join(ROOT, "hemoglyph.exe"), "read", "--json", "--model", MODEL, *paths[i:i + 100]], capture_output=True, check=True).stdout)["images"]
ocr = paddle_ocr(batch=1, engine="onnxruntime"); theirs = [ocr.predict(p)[0]["rec_texts"] for p in paths]; shutil.rmtree(folder)
print("| Text | Pages | Characters | Hemoglyph, right | PaddleOCR, right |\n|---|---|---|---|---|")
for k in pages.KINDS:
    rows = [(evolve.plain(m[2]), evolve.plain([l["text"] for l in g["lines"]]), evolve.plain(t)) for m, g, t in zip(made, mine, theirs) if m[1] == k]; n = sum(len(r[0]) for r in rows)
    print(f"| {k} | {len(rows)} | {n:,} | {100 - 100 * sum(evolve.edits(r[1], r[0]) for r in rows) / n:.2f}% | {100 - 100 * sum(evolve.edits(r[2], r[0]) for r in rows) / n:.2f}% |")
print(f"\nPages with the same text in both: {sum([l['text'] for l in g['lines']] == list(t) for g, t in zip(mine, theirs))} of {len(made)}")
print("\nHow often a line is entirely right, by its score:\n\n| Score | " + " | ".join(pages.KINDS) + " |\n|---|" + "---|" * len(pages.KINDS))
for lo, hi in ((.98, 1.01), (.95, .98), (.9, .95), (.8, .9), (0, .8)):
    row = []
    for k in pages.KINDS:
        got = [evolve.plain([l["text"]]) in {evolve.plain([x]) for x in m[2]} for m, g in zip(made, mine) if m[1] == k for l in g["lines"] if lo <= l["score"] < hi]; row.append(f"{sum(got)} of {len(got)}")
    print(f"| {lo} to {min(hi, 1):g} | " + " | ".join(row) + " |")
