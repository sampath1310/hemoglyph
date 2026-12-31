"""Settings and helpers shared by the baseline scripts.

They compare the tiny models, or with the environment variable HEMOGLYPH_MODEL=mixed what `--model mixed` uses.
judge.py always uses the tiny ones."""
import glob, os, struct
import numpy as np
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IMAGES = os.path.join(ROOT, "testdata", "images")
MODEL = os.environ.get("HEMOGLYPH_MODEL", "tiny"); REC = {"tiny": "tiny_rec", "mixed": "small_rec"}[MODEL]
GOLDEN = os.path.join(ROOT, "testdata", "golden" if MODEL == "tiny" else "golden-mixed")
MODELS = os.path.join(ROOT, "models")
DET = dict(limit_side_len=64, limit_type="min", max_side_limit=4000, thresh=0.3, box_thresh=0.6, unclip_ratio=1.5)

def image_paths(ext="png"): return sorted(glob.glob(os.path.join(IMAGES, "*." + ext)))
def stem(p): return os.path.splitext(os.path.basename(p))[0]

def write_t32(path, a):
    a = np.ascontiguousarray(a, dtype="<f4")
    with open(path, "wb") as f:
        f.write(b"T32\0" + struct.pack("<I", a.ndim) + struct.pack(f"<{a.ndim}I", *a.shape)); f.write(a.tobytes())

def session(kind, threads=0, profile=False):
    import onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1; so.enable_profiling = profile
    return ort.InferenceSession(os.path.join(MODELS, REC if kind == "rec" else "tiny_det", "inference.onnx"), so, providers=["CPUExecutionProvider"])

def paddle_ocr(batch=1, threads=None, **kw):
    from paddleocr import PaddleOCR
    if threads: kw["cpu_threads"] = threads
    # The same downloaded files, which only the ONNX Runtime engine can use.
    if MODEL == "mixed": assert kw.get("engine") == "onnxruntime"; kw.update(text_detection_model_dir=os.path.join(MODELS, "tiny_det"), text_recognition_model_dir=os.path.join(MODELS, REC))
    return PaddleOCR(text_detection_model_name="PP-OCRv6_tiny_det", text_recognition_model_name="PP-OCRv6_" + REC,
        use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False,
        text_det_limit_side_len=DET["limit_side_len"], text_det_limit_type=DET["limit_type"], text_det_thresh=DET["thresh"],
        text_det_box_thresh=DET["box_thresh"], text_det_unclip_ratio=DET["unclip_ratio"], text_rec_score_thresh=0.0,
        text_recognition_batch_size=batch, device="cpu", **kw)
