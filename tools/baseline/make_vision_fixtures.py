"""Writes OpenCV's and Clipper's answers for small random inputs to testdata/vision/*.t32.

Each file is one row of numbers; cases follow each other. The formats are described in vision/vision_tests.blood."""
from common import *
import cv2, pyclipper
OUT = os.path.join(ROOT, "testdata", "vision"); os.makedirs(OUT, exist_ok=True); r = np.random.default_rng(11)
save = lambda name, v: write_t32(os.path.join(OUT, name + ".t32"), np.array(v, np.float32))
def ordered(box):
    p = sorted(list(cv2.boxPoints(box)), key=lambda x: x[0]); a, d = (0, 1) if p[1][1] > p[0][1] else (1, 0); b, c = (2, 3) if p[3][1] > p[2][1] else (3, 2)
    return [float(v) for i in (a, b, c, d) for v in p[i]]
v = []
for i in range(60):
    h, w = r.integers(1, 24, 2); m = (r.random((h, w)) < r.uniform(.2, .9)).astype(np.uint8)
    if i % 3 == 0: m = np.zeros((h, w), np.uint8); [cv2.rectangle(m, tuple(map(int, r.integers(0, 20, 2))), tuple(map(int, r.integers(0, 24, 2))), int(k % 3 != 2), -1) for k in range(5)]
    c, _ = cv2.findContours(m * 255, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE); v += [h, w, *m.flatten(), len(c)]
    for q in c: v += [len(q), *q.flatten(), *ordered(cv2.minAreaRect(q))]
save("contours", v); v = []
for i in range(300):
    n = int(r.integers(3, 12)); p = r.integers(0, 400, (n, 2)).astype(np.int32) if i % 2 else np.rint(cv2.boxPoints(((200, 200), (r.uniform(5, 300), r.uniform(5, 60)), r.uniform(-90, 90)))).astype(np.int32)
    b = cv2.minAreaRect(p); v += [len(p), *p.flatten(), *ordered(b)]
save("rects", v); v = []
for i in range(80):
    h, w = map(int, r.integers(4, 40, 2)); p = (cv2.boxPoints(((w / 2, h / 2), (r.uniform(1, w), r.uniform(1, h)), r.uniform(-90, 90))) + r.uniform(-2, 2, (4, 2))).astype(np.int32)
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, p.reshape(1, -1, 2), 1); v += [h, w, *p.flatten(), *m.flatten()]
save("fills", v); v = []
for i in range(300):
    box = cv2.boxPoints(((r.uniform(100, 300), r.uniform(100, 300)), (r.uniform(4, 300), r.uniform(4, 60)), r.uniform(-90, 90))); ratio = 1.5
    if i % 4 == 0: box = np.float32([[10, 10], [10 + i, 10], [10 + i, 30], [10, 30]]) if i else box
    d = cv2.contourArea(box) * ratio / cv2.arcLength(box, True); o = pyclipper.PyclipperOffset(); o.AddPath(box, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON); e = np.array(o.Execute(d)[0])
    v += [*box.flatten(), d, *ordered(cv2.minAreaRect(e.reshape(-1, 1, 2).astype(np.int32)))]
save("grown", v); v = []
img = cv2.GaussianBlur(r.integers(0, 256, (60, 90, 3), np.uint8), (5, 5), 0); img[20:30, 30:60] = 0; img[25:50, 60:80] = 255; v += [60, 90, *img.flatten()]
for i, (w, h) in enumerate([(96, 64), (45, 30), (117, 48), (20, 48), (320, 48), (90, 60), (33, 200)]): v += [0, w, h, *cv2.resize(img, (w, h)).flatten()]
for i in range(12):
    b = cv2.boxPoints(((r.uniform(20, 70), r.uniform(15, 45)), (r.uniform(8, 80), r.uniform(8, 30)), r.uniform(-90, 90) if i % 3 else 0)); q = np.float32(np.array(ordered(cv2.minAreaRect(b.astype(np.int32)))).reshape(4, 2))
    w = int(max(np.linalg.norm(q[0] - q[1]), np.linalg.norm(q[2] - q[3]))); h = int(max(np.linalg.norm(q[0] - q[3]), np.linalg.norm(q[1] - q[2])))
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [w, 0], [w, h], [0, h]])); v += [1, w, h, *q.flatten(), *cv2.warpPerspective(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_CUBIC).flatten()]
save("images", v)
print("bytes:", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)))
