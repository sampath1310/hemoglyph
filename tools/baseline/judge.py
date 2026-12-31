"""Runs the models in 64-bit precision as a neutral judge between ONNX Runtime and the Blood engine.

judge.py IMAGE...          how far each engine's detection result is from the 64-bit one
judge.py --texts IMAGE...  boxes and text with PaddleOCR's own Python steps around the 64-bit models"""
import sys, subprocess, tempfile, json, yaml; sys.stdout.reconfigure(encoding="utf-8"); from common import *; import cv2, onnx, paddle, paddle.nn.functional as F
from onnx import numpy_helper
paddle.set_device("cpu"); DET_G, REC_G = (onnx.load(os.path.join(MODELS, k, "inference.onnx")).graph for k in ("tiny_det", "tiny_rec"))
def exact(x, g=DET_G):
    v = {i.name: paddle.to_tensor(numpy_helper.to_array(i).astype(np.float64) if numpy_helper.to_array(i).dtype == np.float32 else numpy_helper.to_array(i)) for i in g.initializer}; v[g.input[0].name] = paddle.to_tensor(x.astype(np.float64))
    for n in g.node:
        a = {t.name: onnx.helper.get_attribute_value(t) for t in n.attribute}; i = [v[k] if k else None for k in n.input]; o = n.op_type; pad = lambda: [a["pads"][0], a["pads"][2], a["pads"][1], a["pads"][3]] if "pads" in a else [0, 1, 0, 1]  # otherwise "same" for 2x2
        if o == "Conv": r = F.conv2d(i[0], i[1], i[2] if len(i) > 2 else None, stride=a.get("strides", 1), padding=pad(), groups=a.get("group", 1))
        elif o == "ConvTranspose": r = F.conv2d_transpose(i[0], i[1], i[2] if len(i) > 2 else None, stride=a["strides"])
        elif o == "Add": r = i[0] + i[1]
        elif o == "Mul": r = i[0] * i[1]
        elif o == "Div": r = i[0] / i[1]
        elif o == "Erf": r = paddle.erf(i[0])
        elif o == "Relu": r = F.relu(i[0])
        elif o == "Sigmoid": r = F.sigmoid(i[0])
        elif o == "HardSigmoid": r = paddle.clip(i[0] * a.get("alpha", .2) + a.get("beta", .5), 0, 1)
        elif o == "Concat": r = paddle.concat(i, a["axis"])
        elif o in ("GlobalAveragePool", "ReduceMean"): r = i[0].mean([2, 3], keepdim=True)
        elif o == "Resize": s = [int(q) for q in i[2].numpy()[2:]]; r = i[0].repeat_interleave(s[0], 2).repeat_interleave(s[1], 3)
        elif o == "MaxPool":
            p = pad(); r = F.max_pool2d(F.pad(i[0], [p[2], p[3], p[0], p[1]], value=-1e30), a["kernel_shape"], a["strides"])
        elif o == "Identity": r = i[0]
        elif o == "MatMul": r = paddle.matmul(i[0], i[1])
        elif o == "Softmax": r = F.softmax(i[0], a["axis"])
        elif o == "Transpose": r = i[0].transpose(a["perm"])
        elif o == "Squeeze": r = i[0].squeeze(a["axes"])
        elif o == "Unsqueeze": r = i[0].unsqueeze(a["axes"])
        elif o == "AveragePool": r = F.avg_pool2d(i[0], a["kernel_shape"], a["strides"])
        elif o == "BatchNormalization": q = [1, -1] + [1] * (i[0].ndim - 2); r = (i[0] - i[3].reshape(q)) / paddle.sqrt(i[4].reshape(q) + a["epsilon"]) * i[1].reshape(q) + i[2].reshape(q)
        else: raise NotImplementedError(o)
        v[n.output[0]] = r
    return v[g.output[0].name].numpy()
def texts(paths):
    from paddlex.inference.models.text_detection.processors import DetResizeForTest, NormalizeImage, DBPostProcess
    from paddlex.inference.models.text_recognition.processors import OCRReisizeNormImg, CTCLabelDecode
    from paddlex.inference.pipelines.components import CropByPolys, SortQuadBoxes
    chars = yaml.safe_load(open(os.path.join(MODELS, "tiny_rec", "inference.yml"), encoding="utf-8"))["PostProcess"]["character_dict"]
    resize = DetResizeForTest(limit_side_len=64, limit_type="min", max_side_limit=4000); norm = NormalizeImage(scale=1 / 255.0, mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225], order="hwc")
    post = DBPostProcess(thresh=.3, box_thresh=.6, unclip_ratio=1.5, max_candidates=3000); crop, sort, rn, dec = CropByPolys("quad"), SortQuadBoxes(), OCRReisizeNormImg([3, 48, 320]), CTCLabelDecode(chars)
    det, rec = session("det", 6), session("rec", 6)
    engines = {"64-bit": (lambda x: exact(x), lambda x: exact(x, REC_G)), "ONNX Runtime": (lambda x: det.run(None, {"x": x})[0], lambda x: rec.run(None, {"x": x})[0])}
    for p in paths:
        img = cv2.imread(p); small, shapes = resize([img]); x = norm(small)[0].transpose(2, 0, 1)[None].astype(np.float32); got = {}
        for k, (d, r) in engines.items():
            boxes = post([d(x)], shapes)[0][0]; boxes = sort(boxes) if len(boxes) else []
            got[k] = [(np.asarray(b).astype(int).tolist(), dec([r(rn([c])[0][None])])[0][0]) for b, c in zip(boxes, crop(img, boxes) if len(boxes) else [])]
        got["Blood"] = [(l["box"], l["text"]) for l in json.loads(subprocess.run([os.path.join(ROOT, "hemoglyph.exe"), "read", "--json", p], capture_output=True, check=True).stdout.decode("utf-8"))["images"][0]["lines"]]
        print(f"{stem(p)}: {len(got['64-bit'])} lines in 64-bit. " + "; ".join(f"{k} {'gives exactly the same' if got[k] == got['64-bit'] else 'differs'}" for k in ("ONNX Runtime", "Blood")))
        for k in ("ONNX Runtime", "Blood"): [print(f"    {k} only: {v}") for v in got[k] if v not in got["64-bit"]]; [print(f"    missing from {k}: {v}") for v in got["64-bit"] if v not in got[k]]
if sys.argv[1] == "--texts": texts(sys.argv[2:]); sys.exit()
for path in sys.argv[1:]:
    a = cv2.imread(path); h, w = a.shape[:2]; q = 64 / min(h, w) if min(h, w) < 64 else 1; f = lambda k: max(int(round(int(k * q) / 32) * 32), 32)
    b = cv2.resize(a, (f(w), f(h))).astype(np.float32); m = np.array([.485, .456, .406]); s = np.array([.229, .224, .225]); x = (b * (1 / 255 / s).astype(np.float32) + (-m / s).astype(np.float32)).transpose(2, 0, 1)[None]
    o = session("det", 6); ort = o.run(None, {o.get_inputs()[0].name: x})[0].ravel().astype(np.float64); t = os.path.join(tempfile.mkdtemp(), "map")
    subprocess.run([os.path.join(ROOT, "hemoglyph-check.exe"), "--map", path, t], check=True, cwd=ROOT); mine = np.fromfile(t, "<f4").astype(np.float64); best = exact(x).ravel()
    print(f"{stem(path)}: distance from 64-bit result, largest / average: ONNX Runtime {abs(ort - best).max():.2e} / {abs(ort - best).mean():.2e}, Blood {abs(mine - best).max():.2e} / {abs(mine - best).mean():.2e}")
