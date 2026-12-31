"""Reads one image with PaddleOCR and prints its text, for timing a cold start: read_one.py paddle|onnxruntime IMAGE

The last line on stderr is its peak memory in MB. (Python in a virtual environment runs as two processes, so
measuring from outside would only see the small launcher.)"""
import sys, ctypes; from ctypes import wintypes; sys.stdout.reconfigure(encoding="utf-8")
from common import *
kw = {"engine": "onnxruntime", "engine_config": {"intra_op_num_threads": 6, "inter_op_num_threads": 1}} if sys.argv[1] == "onnxruntime" else {}
print("\n".join(paddle_ocr(batch=1, **kw).predict(sys.argv[2])[0]["rec_texts"]))
class C(ctypes.Structure): _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in "peak ws a b c d pf ppf".split()]
k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = wintypes.HANDLE; f = k.K32GetProcessMemoryInfo; f.argtypes = [wintypes.HANDLE, ctypes.POINTER(C), wintypes.DWORD]
c = C(); c.cb = ctypes.sizeof(C); f(k.GetCurrentProcess(), ctypes.byref(c), c.cb); print(f"\npeak {c.peak / 2**20:.0f}", file=sys.stderr)
