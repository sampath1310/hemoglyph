"""The final comparison, with the tools taking turns: final.py warm ROUNDS | cold ROUNDS IMAGE...

warm: the 21 reference images with the models already loaded (measure.py and hemoglyph-readbench.exe).
cold: from launching the program to its finished output, for one image at a time, and peak memory.
With HEMOGLYPH_MODEL=mixed, PaddleOCR runs only at its best settings."""
import sys, subprocess, re, statistics as st, time, ctypes
from ctypes import wintypes
from common import *
PY = sys.executable; HERE = os.path.dirname(os.path.abspath(__file__)); rounds = int(sys.argv[2])
def table(rows, head): print("| " + " | ".join(head) + " |\n|" + "---|" * len(head)); [print("| " + " | ".join(r) + " |") for r in rows]
def span(v, f="{:,.0f}"): return f"{f.format(st.median(v))} ({f.format(min(v))} to {f.format(max(v))})"
if sys.argv[1] == "warm":
    bench = [os.path.join(ROOT, "hemoglyph-readbench.exe"), "8", "--model", MODEL]; m = os.path.join(HERE, "measure.py")
    tools = {"Blood, default threads": (bench, {}), "Blood, 6 threads": (bench, {"BLOOD_THREADS": "6"}), "PaddleOCR, ONNX Runtime, 6 threads, batch 1 (its best)": ([PY, m, "onnxruntime", "1", "6", "8"], {}),
        "PaddleOCR, ONNX Runtime, default": ([PY, m, "onnxruntime", "6", "default", "8"], {}), "PaddleOCR, PaddlePaddle, default": ([PY, m, "paddle", "6", "default", "8"], {})}
    if MODEL == "mixed": tools = {k: v for k, v in tools.items() if "default" not in k or "Blood" in k}
    totals = {k: [] for k in tools}; images = {k: {} for k in tools}
    for i in range(rounds):
        for k, (cmd, env) in (list(tools.items()) if i % 2 == 0 else list(tools.items())[::-1]):
            out = subprocess.run(cmd, cwd=ROOT, env={**os.environ, **env, "PYTHONIOENCODING": "utf-8"}, capture_output=True, check=True).stdout.decode("utf-8", "replace")
            totals[k].append(float(re.search(r"total median=([\d.]+)", out)[1]))
            for n, v in re.findall(r"image (\S+)\s+median=([\d.]+)", out): images[k].setdefault(n, []).append(float(v))
            print(f"round {i + 1}: {k}: {totals[k][-1]:.0f} ms", flush=True)
    base = st.median(totals["Blood, default threads"])
    table([(k, span(v), f"{st.median(v) / base:.1f}x") for k, v in totals.items()], ("Tool", "21 images, ms (range)", "Time compared with Blood")); print()
    table([(n, *(f"{st.median(images[k][n]):.1f}" for k in tools)) for n in images["Blood, default threads"]], ("Image, ms", *tools))
else:
    class C(ctypes.Structure): _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in "peak ws a b c d pf ppf".split()]
    f = ctypes.windll.kernel32.K32GetProcessMemoryInfo; f.argtypes = [wintypes.HANDLE, ctypes.POINTER(C), wintypes.DWORD]
    def run(cmd):
        t = time.perf_counter(); p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE); _, err = p.communicate(); assert p.returncode == 0; t = time.perf_counter() - t; own = re.search(rb"\npeak (\d+)", err)
        c = C(); c.cb = ctypes.sizeof(C); f(int(p._handle), ctypes.byref(c), c.cb); return t * 1000, float(own[1]) if own else c.peak / 2**20
    one = lambda eng: [PY, os.path.join(HERE, "read_one.py"), eng]
    tools = {"Blood": [os.path.join(ROOT, "hemoglyph.exe"), "read", "--model", MODEL], "PaddleOCR, ONNX Runtime": one("onnxruntime"), "PaddleOCR, PaddlePaddle": one("paddle")}; rows = []
    if MODEL == "mixed": del tools["PaddleOCR, PaddlePaddle"]
    for image in sys.argv[3:]:
        got = {k: [] for k in tools}
        for cmd in tools.values(): run([*cmd, image])
        for _ in range(rounds): [got[k].append(run([*cmd, image])) for k, cmd in tools.items()]
        rows += [(stem(image), k, span([x[0] for x in v]), f"{st.median(x[1] for x in v):.0f}") for k, v in got.items()]
    table(rows, ("Image", "Tool", "Launch to finished, ms (range)", "Peak memory, MB"))
    print(f"\nBlood, all 21 images one after another: peak memory {run([os.path.join(ROOT, 'hemoglyph-readbench.exe'), '1', '--model', MODEL])[1]:.0f} MB")
