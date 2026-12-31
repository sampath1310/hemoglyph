"""Times PaddleOCR on every reference image: measure.py paddle|onnxruntime BATCH THREADS|default SECONDS

Each image runs once to warm up, then the whole set repeats until SECONDS have passed (at least 3 times).
Image decoding is included. Prints the median and range for each image, and the sum of the medians."""
import sys, time
t0 = time.perf_counter()
from common import *
import ctypes, statistics
from ctypes import wintypes
def peak_mb():
    class C(ctypes.Structure): _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in "peak ws a b c d pf ppf".split()]
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = wintypes.HANDLE
    f = k.K32GetProcessMemoryInfo; f.argtypes = [wintypes.HANDLE, ctypes.POINTER(C), wintypes.DWORD]
    c = C(); c.cb = ctypes.sizeof(C); f(k.GetCurrentProcess(), ctypes.byref(c), c.cb); return c.peak / 2**20
engine, batch, threads, seconds = sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4])
kw = {}
if engine == "onnxruntime": kw["engine"] = "onnxruntime"
if threads != "default":
    if engine == "onnxruntime": kw["engine_config"] = {"intra_op_num_threads": int(threads), "inter_op_num_threads": 1}
    else: kw["threads"] = int(threads)
ocr = paddle_ocr(batch=batch, **kw); paths = image_paths()
ocr.predict(paths[0]); print(f"start-up to first result: {time.perf_counter() - t0:.2f} s")
times = {p: [] for p in paths}
for p in paths: ocr.predict(p)
begin = time.perf_counter(); rounds = 0
while rounds < 3 or time.perf_counter() - begin < seconds:
    for p in paths:
        t = time.perf_counter(); ocr.predict(p); times[p].append((time.perf_counter() - t) * 1000)
    rounds += 1
print(f"engine={engine} batch={batch} threads={threads} rounds={rounds}")
for p, v in times.items(): print(f"image {stem(p):22} median={statistics.median(v):.2f} min={min(v):.2f} max={max(v):.2f}")
print(f"total median={sum(statistics.median(v) for v in times.values()):.2f}"); print(f"peak memory {peak_mb():.0f} MB")
