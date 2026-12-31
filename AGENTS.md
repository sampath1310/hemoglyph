# Working on Hemoglyph

For agents and people who change this code. To *use* it, read [skills/hemoglyph/SKILL.md](skills/hemoglyph/SKILL.md).

Hemoglyph reads the text in images. Everything is written in Blood 0.0.28: image decoding, neural networks and geometry.
No C, no Python and no other libraries at run time.

## Commands

```
powershell -ExecutionPolicy Bypass -File tools/get-models.ps1 -Model mixed    download both models (once)
blood check                                                      after every edit
blood test                                                       after every edit
blood build cli/main.blood -o hemoglyph.exe --release
./hemoglyph.exe doctor                                           does it work on this computer?
python evolve/evolve.py --base main --why "..."                  is a change an improvement? (about a minute)
```

`blood guide` explains the language, `blood guide list` its topics, and `blood show NAME` any function. Blood is new, so
look things up instead of guessing. The compiler's hints are usually right.

`evolve.py` needs Python with numpy and Pillow. The tools that compare with PaddleOCR need everything in
`tools/baseline/requirements.lock.txt`.

## Where things are

[docs/architecture.md](docs/architecture.md) explains the parts and the path an image takes. In short:

| To change | Look in |
|---|---|
| Commands, JSON, error codes, the MCP server | `cli/` |
| The library's interface | `hemoglyph.blood` |
| Which lines are found, how they are read | `reading/` |
| Resizing, outlines, straightening | `vision/` |
| Speed of the networks | `engine/`, `nn/fast/` |
| Support for another model's operations | `onnx/`, `engine/build.blood`, `nn/ref/`, `nn/fast/` |

## Rules

1. **The library may use threads and nothing else.** No files, network or environment: callers pass in bytes. Blood
   enforces this through `caps` in `package.blood`. File access belongs in `cli/`.
2. **Threads never change a result.** Output is the same bit for bit on 1 or 16 threads.
3. **Every fast operation has a plain version** in `nn/ref/` and a test that compares them. Write the plain one first.
4. **Bad input gives an error, never a crash.** That includes damaged images and model files.
5. **The JSON format and error codes are a promise.** Adding a field is fine. Removing or renaming one means raising
   `FORMAT` in `cli/output.blood` and updating the skill.
6. **The MCP server only reads, and only inside the allowed folders.** `tools/test-mcp.py` tries to get out. Add new
   tricks there.
7. **Never publish, push or merge on your own.** A person does that.

## Improving it

Work in this loop:

1. **Read [evolve/experiments.jsonl](evolve/experiments.jsonl)**, one attempt per line, so that you don't repeat a failure.
2. **Make one change** on its own branch, with a reason you can state in a sentence.
3. **Run `evolve.py`.** It builds your version and the base, has both read freshly drawn pages whose true text is known,
   and compares accuracy, speed and size. It adds the result to `experiments.jsonl`, whatever the result is.
4. **Act on the verdict:**

| Verdict | Meaning | What to do |
|---|---|---|
| `better` | Something improved, nothing got worse | Commit it with the new line in `experiments.jsonl`, and propose it to a person |
| `trade_off` | One thing improved, another got worse | Explain both sides. A person decides |
| `no_gain`, `worse` | Not worth keeping | Undo the change. Keep and commit the line in `experiments.jsonl` |
| `broken` | It doesn't build, or a test fails | Fix it, then run again |
| `refused` | It changes what decides the result | Propose that part separately, for a person to judge |

Existing tests, `testdata/`, `testkit/`, `dev/` and `evolve/` decide what counts as good, so one proposal can't change both them and
the code. New test files are welcome. Pages are different each time, so a change can't be fitted to them; `--seed`
repeats a run. Don't run `evolve.py` again just to get a luckier verdict.

Close other programs first: a busy computer makes the speed figures unreliable. `python evolve/test_evolve.py` checks the
judge itself.

`evolve.py` judges only the default model, `tiny`. For a change that affects `mixed`, also run the mixed checks below and compare
its speed by hand with `hemoglyph-readbench.exe 8 --model mixed`, built from `dev/readbench/main.blood`.

**Most promising next:** let `evolve.py` judge the mixed model too, then make that model faster. About 87% of the time it takes
to read a line goes to 1x1 convolutions that already run near the processor's limit, so look for work to leave out.

## Before you say it is done

- `blood check` and `blood test` pass.
- With the reference images (`tools/baseline/get_images.py`, then `make_golden.py`): `sh tools/test-cli.sh` passes, and so
  does `hemoglyph-check.exe`, built from `dev/check/main.blood`.
- The same for the mixed model: `make_golden.py` with the environment variable `HEMOGLYPH_MODEL=mixed`, then
  `hemoglyph-check.exe --model mixed`. `test-cli.sh` includes it when it is downloaded.
- Advice in the skill has been tried, not assumed. Agents follow it to the letter.
- Documents say what the program does now. Each fact is in one place: use in the skill, structure in
  `docs/architecture.md`, measurements in `docs/results.md`.
