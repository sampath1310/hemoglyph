"""Checks the judge itself: proposals whose right verdict is known, each in a copy of this repository."""
import json, os, shutil, stat, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8"); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); top = tempfile.mkdtemp(prefix="hemoglyph-judge-"); copy = os.path.join(top, "copy"); bad = 0
git = lambda *a: subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *a], cwd=copy, check=True, capture_output=True)
def edit(path, old, new):
    p = os.path.join(copy, path); s = open(p, encoding="utf-8").read(); assert s.count(old) == 1, (path, old); open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, new))
def judge(name, want, base="HEAD"):
    global bad
    subprocess.run([sys.executable, "evolve/evolve.py", "--base", base, "--why", name, "--models", os.path.join(ROOT, "models"), "--pages", "40", "--rounds", "8", "--seed", "1"], cwd=copy, capture_output=True)
    e = json.loads(open(os.path.join(copy, "evolve", "experiments.jsonl"), encoding="utf-8").read().splitlines()[-1]); ok = e["why"] == name and e["verdict"] == want[0] and all(e.get(k) == v for k, v in want[1].items()); bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {e['verdict']} {e.get('gains', '')} {e.get('losses', '')} {e.get('reason', '')[:110]!r}" + ("" if ok else f"\n     {e}"))
READ = "    match try o.reader.read(pixels, mut o.desk) {"; SLOW = "    let _ = try o.reader.read(pixels, mut o.desk)\n" + READ
try:
    subprocess.run(["git", "clone", "-q", "--no-local", ROOT, copy], check=True); reset = lambda: git("checkout", "-q", "--", ".")
    edit("reading/reader.blood", "/// Finds the lines of text in an image, in reading order.", "/// Finds the lines of text in an image, from top to bottom."); judge("only a comment", ("no_gain", {})); reset()
    edit("hemoglyph.blood", READ, SLOW); judge("reads everything twice", ("worse", {"losses": ["speed"]}))
    git("commit", "-q", "-m", "slow", "hemoglyph.blood"); edit("hemoglyph.blood", SLOW, READ); judge("no longer reads everything twice", ("better", {"gains": ["speed"]})); git("reset", "-q", "--hard", "HEAD~1")
    edit("cli/output.blood", "text: l.text.clone()", 'text: l.text.replace("e", "c")'); judge("misreads e as c", ("worse", {})); reset()
    edit("hemoglyph.blood", "    match try o.reader.read(pixels, mut o.desk) {", "    match try o.reader.reed(pixels, mut o.desk) {"); judge("doesn't build", ("broken", {})); reset()
    edit("cli/main_tests.blood", 'assert request(["doctor", "--json"])? ==', 'assert request(["doctor", "--json"])? !='); judge("changes a test", ("refused", {})); reset()
    os.remove(os.path.join(copy, "vision", "vision_tests.blood")); judge("removes a test", ("refused", {})); reset()
    edit("evolve/evolve.py", "hi < .985", "hi < 9"); judge("changes the judge", ("refused", {})); reset()
finally: shutil.rmtree(top, onexc=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
print(bad, "failed"); sys.exit(bad > 0)
