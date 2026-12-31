"""Judges a proposed change against the current version, and records the result.

    python evolve/evolve.py --base REF --why "what was changed and why it should help"

The proposal is what is in this folder now. The base is any commit, normally the main branch. Both are
built and compared on freshly drawn pages whose true text is known, and by speed and size.

Verdicts: better (something improved, nothing got worse), no_gain, worse, trade_off (a person must
decide), broken (doesn't build, or fails a test), refused (changes the judge or existing tests).
Exit code: 0 for better, 1 otherwise. This never commits, merges or publishes anything."""
import argparse, datetime, hashlib, json, os, random, shutil, statistics, subprocess, sys, tempfile, time, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
LEDGER = os.path.join(ROOT, "evolve", "experiments.jsonl"); CACHE = os.path.join(ROOT, ".blood", "evolve"); EXE = ".exe" if os.name == "nt" else ""
sys.stdout.reconfigure(encoding="utf-8")

def run(*cmd, cwd=ROOT, check=True):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True); out = (p.stdout + p.stderr).decode("utf-8", "replace")
    if check and p.returncode: raise Broken(f"{' '.join(cmd[:3])}: " + out.strip()[-600:])
    return out
class Broken(Exception): pass

def judge_file(p):
    """The files that decide what counts as good. A proposal may add tests, but not change these."""
    return p.startswith(("evolve/", "testdata/", "testkit/", "dev/", "tools/test-")) or p.endswith("_tests.blood")
def touched(base):
    rows = [l.split("\t") for l in run("git", "diff", "--name-status", "--no-renames", base).splitlines() if "\t" in l]
    bad = [p for s, p in rows if judge_file(p) and s != "A" and p != "evolve/experiments.jsonl"]
    old = run("git", "show", f"{base}:evolve/experiments.jsonl", check=False) if any(p == "evolve/experiments.jsonl" and s == "M" for s, p in rows) else ""
    if old and not open(LEDGER, encoding="utf-8").read().startswith(old.replace("\r\n", "\n").rstrip("\n")): bad.append("evolve/experiments.jsonl (old entries changed)")
    new = run("git", "ls-files", "--others", "--exclude-standard").splitlines()
    return bad, bool(rows or new)

def fingerprint(base):
    """A short name for exactly this proposal, new files included."""
    h = hashlib.sha256(run("git", "diff", base, "--", ".", ":!evolve/experiments.jsonl").encode())
    for f in run("git", "ls-files", "--others", "--exclude-standard").splitlines(): h.update(f.encode()); h.update(open(os.path.join(ROOT, f), "rb").read())
    return h.hexdigest()[:12]

def build(folder, out): os.makedirs(CACHE, exist_ok=True); run("blood", "build", "cli/main.blood", "-o", out, "--release", cwd=folder); return out
def build_base(sha):
    out = os.path.join(CACHE, sha + EXE)
    if os.path.exists(out): return out
    tree = tempfile.mkdtemp(prefix="hemoglyph-base-")
    try: run("git", "worktree", "add", "--detach", "--force", tree, sha); return build(tree, out)
    finally: run("git", "worktree", "remove", "--force", tree, check=False)

def read(exe, models, paths):
    out = []
    for i in range(0, len(paths), 100):
        p = subprocess.run([exe, "read", "--json", "--models", models, *paths[i:i + 100]], capture_output=True)
        try: d = json.loads(p.stdout.decode("utf-8")); out += [[l["text"] for l in x["lines"]] for x in d["images"]]
        except (ValueError, KeyError) as e: raise Broken(f"reading failed, exit code {p.returncode}: {e!r} {p.stdout[-200:]!r} {p.stderr[-200:]!r}")
    return out
def plain(lines): return "".join(unicodedata.normalize("NFKC", "".join(lines)).split())
def edits(a, b):
    """The number of characters to insert, remove or replace to turn a into b."""
    if a == b: return 0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1): last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]
def interval(values, f, rnd):
    """The middle 95% of f over resampled values: how far chance alone could move it."""
    s = sorted(f(rnd.choices(values, k=len(values))) for _ in range(2000)); return s[50], s[1949]

def compare(base, cand, models, pages, rounds, rnd):
    import pages as drawing
    folder = tempfile.mkdtemp(prefix="hemoglyph-pages-"); n, gains, losses = {}, [], []
    try:
        seed = rnd.randrange(1 << 30); made = drawing.make(seed, pages, folder); paths = [p for p, _, _ in made]
        a, b = read(base, models, paths), read(cand, models, paths); truth = [plain(t) for _, _, t in made]
        ea, eb = [edits(plain(x), t) for x, t in zip(a, truth)], [edits(plain(x), t) for x, t in zip(b, truth)]; chars = sum(map(len, truth))
        lo, hi = interval([y - x for x, y in zip(ea, eb)], sum, rnd); n["accuracy"] = dict(base=round(100 - 100 * sum(ea) / chars, 3), proposal=round(100 - 100 * sum(eb) / chars, 3), characters=chars, wrong=[sum(ea), sum(eb)], pages_changed=sum(x != y for x, y in zip(a, b)), seed=seed)
        n["accuracy"]["by_kind"] = {k: [round(100 - 100 * sum(e for e, m in zip(es, made) if m[1] == k) / sum(len(t) for t, m in zip(truth, made) if m[1] == k), 2) for es in (ea, eb)] for k in drawing.KINDS}
        if hi < 0: gains.append("accuracy")
        elif lo > 0 or sum(eb) > sum(ea) * 1.01: losses.append("accuracy")
        some = paths[:24]; ratios, times = [], ([], [])
        for i in range(rounds + 1):
            t = [0, 0]
            for which in ((0, 1) if i % 2 else (1, 0)): s = time.perf_counter(); subprocess.run([(base, cand)[which], "read", "--json", "--models", models, *some], capture_output=True); t[which] = time.perf_counter() - s
            if i: ratios.append(t[1] / t[0]); times[0].append(t[0]); times[1].append(t[1])  # The first round warms up.
        lo, hi = interval(ratios, statistics.median, rnd); n["speed"] = dict(base_ms=round(1000 * statistics.median(times[0]), 1), proposal_ms=round(1000 * statistics.median(times[1]), 1), time_ratio=round(statistics.median(ratios), 4), range=[round(lo, 4), round(hi, 4)], images=len(some), rounds=rounds)
        if hi < .985: gains.append("speed")
        elif lo > 1.015: losses.append("speed")
        x, y = os.path.getsize(base), os.path.getsize(cand); n["size"] = dict(base=x, proposal=y)
        if y < x * .97: gains.append("size")
        elif y > x * 1.03: losses.append("size")
        golden = os.path.join(ROOT, "testdata", "golden"); images = os.path.join(ROOT, "testdata", "images")
        names = sorted(f[:-9] for f in os.listdir(golden) if f.endswith(".text.txt") and os.path.exists(os.path.join(images, f[:-9] + ".png"))) if os.path.isdir(golden) else []
        if names:
            want = [[l.split("\t", 1)[1] for l in open(os.path.join(golden, m + ".text.txt"), encoding="utf-8").read().split("\n") if "\t" in l] for m in names]; ps = [os.path.join(images, m + ".png") for m in names]
            same = [sum(len(g) == len(w) and g[i] == w[i] for g, w in zip(read(e, models, ps), want) for i in range(len(w))) for e in (base, cand)]; n["same_as_paddleocr"] = dict(base=same[0], proposal=same[1], lines=sum(map(len, want)))
            # Reading differently from PaddleOCR is only welcome when it is closer to the truth.
            if same[1] < same[0] and "accuracy" not in gains: losses.append("agreement with PaddleOCR")
        return n, gains, losses
    finally: shutil.rmtree(folder, ignore_errors=True)

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--base", required=True); a.add_argument("--why", required=True); a.add_argument("--models", default=os.path.join(ROOT, "models"))
    a.add_argument("--pages", type=int, default=240); a.add_argument("--rounds", type=int, default=14); a.add_argument("--seed", type=int, help="repeat an earlier run; by default the pages are new each time"); a = a.parse_args()
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30); rnd = random.Random(seed)
    base = run("git", "rev-parse", "--verify", a.base + "^{commit}").strip(); entry = dict(date=datetime.date.today().isoformat(), why=a.why, base=base[:12], proposal=fingerprint(base), seed=seed)
    try:
        bad, changed = touched(base)
        if not changed: raise SystemExit("nothing has changed since " + a.base)
        if bad: entry.update(verdict="refused", reason="changes what decides the result: " + ", ".join(bad) + ". Propose that separately, for a person to judge.")
        else:
            run("blood", "check"); run("blood", "test"); cand = build(ROOT, os.path.join(CACHE, "proposal" + EXE)); run(cand, "doctor", "--models", a.models)
            numbers, gains, losses = compare(build_base(base), cand, a.models, a.pages, a.rounds, rnd)
            entry.update(verdict={(1, 0): "better", (0, 1): "worse", (1, 1): "trade_off", (0, 0): "no_gain"}[bool(gains), bool(losses)], gains=gains, losses=losses, **numbers)
    except Broken as e: home = os.path.expanduser("~"); entry.update(verdict="broken", reason=str(e).replace(home, "~").replace(home.replace("\\", "/"), "~"))
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(json.dumps(entry, ensure_ascii=False, indent=1)); sys.exit(entry["verdict"] != "better")
if __name__ == "__main__": main()
