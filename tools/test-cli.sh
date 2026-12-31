#!/bin/sh
# Tests the built program: output, JSON, messages and exit codes. Usage: tools/test-cli.sh [hemoglyph.exe]
cd "$(dirname "$0")/.." || exit 2
exe=${1:-./hemoglyph.exe}; t=$(mktemp -d); bad=0; img=testdata/images
trap 'rm -rf "$t"' EXIT
# expect NAME CODE STDOUT-PATTERN STDERR-PATTERN ARGS...   A pattern of '' means "must be empty".
expect() {
  name=$1 code=$2 out=$3 err=$4; shift 4
  "$exe" "$@" >"$t/out" 2>"$t/err"; got=$?
  why=
  [ $got = "$code" ] || why="exit code $got instead of $code"
  if [ -z "$out" ]; then [ -s "$t/out" ] && why="$why; unexpected output"; else grep -qE -- "$out" "$t/out" || why="$why; output lacks '$out'"; fi
  if [ -z "$err" ]; then [ -s "$t/err" ] && why="$why; unexpected message"; else grep -qE -- "$err" "$t/err" || why="$why; message lacks '$err'"; fi
  if [ -z "$why" ]; then echo "ok   $name"; else echo "FAIL $name: $why"; cat "$t/out" "$t/err"; bad=$((bad+1)); fi
}
mkdir -p "$t/m/tiny_det" "$t/m/tiny_rec" "$t/n/tiny_det" "$t/n/tiny_rec" "$t/日本"
cp models/tiny_rec/inference.* "$t/m/tiny_rec/"; head -c 200000 models/tiny_det/inference.onnx >"$t/m/tiny_det/inference.onnx"
cp models/tiny_det/inference.onnx "$t/n/tiny_det/"; cp models/tiny_rec/inference.onnx "$t/n/tiny_rec/"; head -200 models/tiny_rec/inference.yml >"$t/n/tiny_rec/inference.yml"
head -c 3000 $img/print-en.png >"$t/cut.png"; echo hello >"$t/text.png"; : >"$t/empty.png"; cp $img/tiny.png "$t/日本/画 像.png"; cp $img/tiny.png "$t/-dash.png"
# A valid file that claims 60000 x 60000 pixels.
tools/baseline/.venv/Scripts/python.exe -c "
import struct, sys, zlib
c = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
open(sys.argv[1], 'wb').write(b'\\x89PNG\\r\\n\\x1a\\n' + c(b'IHDR', struct.pack('>IIBBBBB', 60000, 60000, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(bytes(100))) + c(b'IEND', b''))" "$(cygpath -m "$t")/huge.png"
w=$(cygpath -m "$t" 2>/dev/null || echo "$t")

expect "text"                    0 '^Invoice No.20418-B Total: \$1,284.50$' '' read $img/print-en.png
expect "no text"                 0 '' '' read $img/blank.png
expect "no text, JSON"           0 '"ok":true,"width":[0-9]+,"height":[0-9]+,"lines":\[\]' '' read --json $img/blank.png
expect "two images"              0 '^== testdata/images/tiny.png$' '' read $img/print-en.png $img/tiny.png
expect "JPEG"                    0 'Invoice' '' read $img/print-en.jpg
expect "path with other letters" 0 '^OK7$' '' read "$w/日本/画 像.png"
expect "missing image"           1 '' 'no-such.png: can.t read the file' read no-such.png
expect "folder instead of image" 1 '' "can.t read the file" read testdata
expect "others continue"         1 '^OK7$' 'no-such.png' read no-such.png $img/tiny.png
expect "not an image"            1 '' 'not an image, or not a kind' read "$w/text.png"
expect "empty file"              1 '' 'not an image, or not a kind' read "$w/empty.png"
expect "damaged image"           1 '' 'the image is damaged' read "$w/cut.png"
expect "huge image"              1 '' 'too large: 60000x60000' read "$w/huge.png"
expect "JSON: missing image"     1 '"image":"no-such.png","ok":false,"error":\{"code":"file_unreadable"' '' read --json no-such.png $img/tiny.png
expect "JSON: not an image"      1 '"code":"image_unsupported"' '' read --json "$w/text.png"
expect "JSON: damaged image"     1 '"code":"image_damaged"' '' read --json "$w/cut.png"
expect "JSON: huge image"        1 '"code":"image_too_large"' '' read --json "$w/huge.png"
expect "JSON: missing models"    1 '^\{"version":1,"ok":false,"error":\{"code":"models_missing".*get-models' '' read --json $img/tiny.png --models nowhere
expect "JSON: damaged model"     1 '"code":"models_unusable"' '' read --json $img/tiny.png --models "$w/m"
expect "JSON: wrong arguments"   2 '"code":"bad_arguments"' '' read --json
expect "missing models"          1 '' 'get-models.ps1' read $img/tiny.png --models nowhere
expect "damaged model"           1 '' 'detection model: .*damaged' read $img/tiny.png --models "$w/m"
expect "short character list"    1 '' 'its list has' read $img/tiny.png --models "$w/n"
expect "doctor"                  0 '^ok: hemoglyph .* reads correctly$' '' doctor
expect "doctor, JSON"            0 '"version":1,"ok":true.*"model":"tiny"' '' doctor --json
expect "doctor, no models"       1 '"code":"models_missing"' '' doctor --json --models nowhere
expect "help"                    0 '^usage: hemoglyph read' '' --help
expect "version"                 0 '^hemoglyph [0-9.]+$' '' --version
expect "no arguments"            2 '' 'usage: hemoglyph read'
expect "unknown command"         2 '' 'unknown command: write' write x.png
expect "unknown option"          2 '' 'unknown option for read: --fast' read x.png --fast
expect "no image"                2 '' 'no image given' read
expect "models without a folder" 2 '' 'needs a folder' read x.png --models
expect "model without a name"    2 '' 'needs a name: tiny or mixed' read x.png --model
expect "unknown model"           2 '' 'unknown model: small. Use tiny or mixed' read x.png --model small
expect "JSON: unknown model"     2 '"code":"bad_arguments","message":"unknown model' '' read --json x.png --model small
expect "tiny by name"            0 '^OK7$' '' read $img/tiny.png --model tiny
expect "mixed isn't downloaded"  1 '"code":"models_missing".*get-models.ps1 -Model mixed' '' read --json $img/tiny.png --model mixed --models "$w/n"
if [ -f models/small_rec/inference.onnx ]; then
  expect "mixed: Japanese"       0 '^駅の改札口で待ち合わせましょう$' '' read --model mixed $img/print-ja.png
  expect "mixed: English"        0 '^Invoice No. 20418-B Total: \$1,284.50$' '' read --model mixed $img/print-en.png
  expect "mixed: doctor"         0 '"ok":true.*"model":"mixed"' '' doctor --json --model mixed
else echo "skip the mixed model: run tools/get-models.ps1 -Model mixed"; fi
expect "mcp without a folder"    2 '' 'at least one --allow' mcp
expect "mcp with a wrong folder" 1 '' 'allow' mcp --allow nowhere
"$exe" read --json $img/*.png no-such.png >"$t/all.json" 2>/dev/null
tools/baseline/.venv/Scripts/python.exe - "$w/all.json" <<'P' || bad=$((bad+1))
import json, sys, glob, os
d = json.load(open(sys.argv[1], encoding="utf-8")); n = 0
assert d["version"] == 1 and d["images"][-1]["error"]["code"] == "file_unreadable"
d = d["images"][:-1]
for p in d:
    assert p["ok"]
    want = [l.split("\t", 1)[1] for l in open("testdata/golden/" + os.path.splitext(os.path.basename(p["image"]))[0] + ".text.txt", encoding="utf-8").read().split("\n") if "\t" in l]
    assert [l["text"] for l in p["lines"]] == want, p["image"]; n += len(want)
print(f"ok   JSON of all images is valid and matches PaddleOCR: {len(d)} images, {n} lines")
P
tools/baseline/.venv/Scripts/python.exe tools/test-mcp.py "$exe" "$w" || bad=$((bad+1))
echo "$bad failed"; [ $bad = 0 ]
