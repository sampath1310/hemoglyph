"""Writes reference data for every image to testdata/golden/, or testdata/golden-mixed/ with HEMOGLYPH_MODEL=mixed.

Runs PaddleOCR's own Python processing steps around ONNX Runtime, one text line at a time, and
checks that the result agrees with PaddleOCR run normally on both of its engines (mixed: on ONNX Runtime).

  NAME.boxes.txt   one box per line: x0 y0 x1 y1 x2 y2 x3 y3 score, in reading order
  NAME.text.txt    one line per box: score, tab, text
  NAME.det_out.t32 probability map
  For the images in DETAIL also: det_in.t32, and for each line N: crop.N.t32, rec_in.N.t32,
  rec_out.N.t32 (full probabilities, first three lines only)
"""
import sys, yaml
from common import *
import cv2
from paddlex.inference.models.text_detection.processors import DetResizeForTest, NormalizeImage, DBPostProcess
from paddlex.inference.models.text_recognition.processors import OCRReisizeNormImg, CTCLabelDecode
from paddlex.inference.pipelines.components import CropByPolys, SortQuadBoxes
DETAIL = {"print-en", "slanted", "vertical", "tiny", "photo-zh-1"}

def main():
    os.makedirs(GOLDEN, exist_ok=True)
    det, rec = session("det"), session("rec")
    chars = yaml.safe_load(open(os.path.join(MODELS, REC, "inference.yml"), encoding="utf-8"))["PostProcess"]["character_dict"]
    resize = DetResizeForTest(limit_side_len=DET["limit_side_len"], limit_type=DET["limit_type"], max_side_limit=DET["max_side_limit"])
    norm = NormalizeImage(scale=1 / 255.0, mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225], order="hwc")
    post = DBPostProcess(thresh=DET["thresh"], box_thresh=DET["box_thresh"], unclip_ratio=DET["unclip_ratio"], max_candidates=3000)
    crop, sort, rn, dec = CropByPolys("quad"), SortQuadBoxes(), OCRReisizeNormImg([3, 48, 320]), CTCLabelDecode(chars)
    mine = {}
    for p in image_paths():
        name = stem(p); img = cv2.imread(p); out = lambda s: os.path.join(GOLDEN, name + "." + s)
        small, shapes = resize([img]); x = norm(small)[0].transpose(2, 0, 1)[None].astype(np.float32)
        y = det.run(None, {"x": x})[0]
        boxes, scores = post([y], shapes); boxes, scores = boxes[0], scores[0]
        order = {b.tobytes(): s for b, s in zip(boxes, scores)}
        boxes = sort(boxes) if len(boxes) else []
        write_t32(out("det_out.t32"), y)
        if name in DETAIL: write_t32(out("det_in.t32"), x)
        with open(out("boxes.txt"), "w", newline="\n") as f:
            for b in boxes: f.write(" ".join(str(int(v)) for v in np.asarray(b).reshape(-1)) + f" {order[np.asarray(b).tobytes()]:.6f}\n")
        texts = []
        for i, c in enumerate(crop(img, boxes) if len(boxes) else []):
            r = rn([c])[0][None]; o = rec.run(None, {"x": r})[0]; t, s = dec([o]); texts.append((s[0], t[0]))
            if name in DETAIL:
                write_t32(out(f"crop.{i}.t32"), c.astype(np.float32)); write_t32(out(f"rec_in.{i}.t32"), r)
                if i < 3: write_t32(out(f"rec_out.{i}.t32"), o)
        with open(out("text.txt"), "w", encoding="utf-8", newline="\n") as f:
            for s, t in texts: f.write(f"{s:.6f}\t{t}\n")
        mine[name] = (np.array(boxes).tolist(), [t for _, t in texts])
        print(f"{name:22} input {x.shape[3]}x{x.shape[2]}  boxes {len(boxes):3}  characters {sum(len(t) for _, t in texts)}")
    for label, kw in (("PaddlePaddle, batch 1", {}), ("PaddlePaddle, batch 6", dict(batch=6)), ("ONNX Runtime, batch 1", dict(engine="onnxruntime"))):
        if MODEL == "mixed" and "engine" not in kw: continue
        ocr = paddle_ocr(**kw); lines = same = boxdiff = 0
        for p in image_paths():
            r = ocr.predict(p)[0]; b, t = mine[stem(p)]
            if np.array(r["dt_polys"]).tolist() != b: boxdiff += 1
            lines += max(len(t), len(r["rec_texts"])); same += sum(a == c for a, c in zip(t, r["rec_texts"]))
            for a, c in zip(t, r["rec_texts"]):
                if a != c: print(f"  differs in {stem(p)}: reference {a!r}, {label} {c!r}")
        print(f"PaddleOCR on {label}: {same}/{lines} lines identical, {boxdiff} images with different boxes")
main()
