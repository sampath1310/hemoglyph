"""Tests `hemoglyph mcp` the way an agent uses it, including attempts to leave the allowed folder.
Usage: test-mcp.py PROGRAM EMPTY-FOLDER"""
import json, os, shutil, subprocess, sys; sys.stdout.reconfigure(encoding="utf-8")
exe, base = os.path.abspath(sys.argv[1]), os.path.join(os.path.abspath(sys.argv[2]), "mcp"); root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok_dir, secret = os.path.join(base, "Allowed"), os.path.join(base, "Allowed-not"); os.makedirs(os.path.join(ok_dir, "sub")); os.makedirs(secret)
sample = os.path.join(root, "testdata", "images", "tiny.png")
for d in (ok_dir, os.path.join(ok_dir, "sub"), secret, base): shutil.copy(sample, os.path.join(d, "a.png"))
shutil.copy(os.path.join(root, "testdata", "images", "print-ja.png"), os.path.join(ok_dir, "ja.png"))
open(os.path.join(ok_dir, "text.png"), "w").write("hello")
with open(os.path.join(ok_dir, "big.png"), "wb") as f: f.truncate(200 << 20)
if os.name == "nt": subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(ok_dir, "link"), secret], check=True, capture_output=True)
else: os.symlink(secret, os.path.join(ok_dir, "link"))
bad = 0
def check(name, good, got=""):
    global bad; print(f"ok   mcp: {name}" if good else f"FAIL mcp: {name}: {got}"); bad += not good
def talk(messages, *extra):
    p = subprocess.run([exe, "mcp", "--allow", ok_dir, *extra], input="".join(json.dumps(m) + "\n" for m in messages).encode(), capture_output=True, timeout=60)
    out = [json.loads(l) for l in p.stdout.decode("utf-8").splitlines()]; return p, {m.get("id"): m for m in out}
hello = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}]
call = lambda i, a, name="read_text": {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": a}}
good = {"relative path": "a.png", "subfolder": "sub/a.png", "full path": os.path.join(ok_dir, "a.png"), "other slashes and case": os.path.join(ok_dir, "a.png").replace("\\", "/").upper() if os.name == "nt" else "a.png", "dots that stay inside": "sub/../a.png"}
outside = {"dots": "../a.png", "dots in a full path": ok_dir + "/../a.png", "neighbour with a longer name": os.path.join(secret, "a.png"), "through a link": "link/a.png", "another folder": sample, "system file": "C:/Windows/win.ini", "network share": "\\\\127.0.0.1\\c$\\Windows\\win.ini", "network share, slashes": "//127.0.0.1/c$/Windows/win.ini", "device path": "\\\\?\\" + os.path.join(secret, "a.png"), "drive without slash": "C:a.png", "empty": "", "the folder itself": ok_dir, "é:": "é:x"}
inside = {"missing file": ("none.png", "file_unreadable"), "text file": ("text.png", "image_unsupported"), "very large file": ("big.png", "file_too_large"), "subfolder as a file": ("sub", "file_unreadable")}
if os.name == "nt": inside["device name"] = ("CON", "")
asks = [(k, v, None) for k, v in good.items()] + [(k, v, "path_not_allowed") for k, v in outside.items()] + [(k, *v) for k, v in inside.items()]
p, r = talk(hello + [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}] + [call(i + 10, {"path": v}) for i, (_, v, _) in enumerate(asks)] + [call(2, {}), call(3, {"path": "a.png", "x": 1}), call(4, {}, "nothing"), call(5, {"path": "a.png"}), call(6, {"path": "a.png", "model": "tiny"}), call(7, {"path": "a.png", "model": "huge"}), call(8, {"path": "../a.png", "model": "mixed"})])
check("ends cleanly with its input", p.returncode == 0 and not p.stderr, (p.returncode, p.stderr))
check("warns about untrusted text", "untrusted" in r[0]["result"].get("instructions", ""), r[0])
tools = r[1]["result"]["tools"]; check("offers one read-only tool", [t["name"] for t in tools] == ["read_text"] and tools[0]["annotations"]["readOnlyHint"], tools)
for i, (name, path, code) in enumerate(asks):
    x = r[i + 10].get("result", {})
    if code is None: check(name, x.get("structuredContent", {}).get("lines", [{}])[0].get("text") == "OK7", r[i + 10])
    else: check(f"refuses: {name}", x.get("isError") is True and x["content"][0]["text"].startswith(code), r[i + 10])
check("missing argument", "error" in r[2] or r[2]["result"].get("isError"), r[2]); check("unknown argument", "error" in r[3] or r[3]["result"].get("isError"), r[3]); check("unknown tool", "error" in r[4], r[4])
usual = lambda r: r[1]["result"]["tools"][0]["inputSchema"]["properties"]["model"]; check("offers both models", usual(r)["enum"] == ["tiny", "mixed"] and usual(r)["default"] == "tiny", usual(r))
check("model by name", "structuredContent" in r[6]["result"], r[6]); check("unknown model", r[7]["result"].get("isError") and r[7]["result"]["content"][0]["text"].startswith("bad_arguments"), r[7]); check("refuses: dots, with another model", r[8]["result"].get("isError") and r[8]["result"]["content"][0]["text"].startswith("path_not_allowed"), r[8])
check("still works after all that", r[5]["result"]["structuredContent"]["lines"][0]["text"] == "OK7", r[5])
p, r = talk(hello + [call(1, {"path": "a.png"})], "--models", secret); check("missing models are explained", r[1]["result"]["isError"] and "models_missing" in r[1]["result"]["content"][0]["text"], r[1])
# Only the tiny models are there: mixed is explained, and tiny goes on working.
part = os.path.join(base, "part"); [shutil.copytree(os.path.join(root, "models", d), os.path.join(part, d)) for d in ("tiny_det", "tiny_rec")]
p, r = talk(hello + [call(1, {"path": "a.png", "model": "mixed"}), call(2, {"path": "a.png"})], "--models", part)
check("a missing mixed model is explained", "models_missing" in r[1]["result"]["content"][0]["text"] and "-Model mixed" in r[1]["result"]["content"][0]["text"], r[1]); check("tiny works without it", "structuredContent" in r[2]["result"], r[2])
if os.path.exists(os.path.join(root, "models", "small_rec", "inference.onnx")):
    text = lambda x: [l["text"] for l in x["result"]["structuredContent"]["lines"]]; kana = "駅の改札口で待ち合わせましょう"
    p, r = talk(hello + [call(i, {"path": "ja.png", **m}) for i, m in enumerate(({"model": "mixed"}, {}, {"model": "mixed"}), 1)]); check("mixed reads Japanese, tiny doesn't, in turns", kana in text(r[1]) and kana not in text(r[2]) and text(r[1]) == text(r[3]), r)
    p, r = talk(hello + [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, call(2, {"path": "ja.png"}), call(3, {"path": "ja.png", "model": "tiny"})], "--model", "mixed"); check("started with mixed", usual(r)["default"] == "mixed" and kana in text(r[2]) and kana not in text(r[3]), r)
else: print("skip mcp: the mixed model: run tools/get-models.ps1 -Model mixed")
sys.exit(bad > 0)
