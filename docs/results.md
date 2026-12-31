# Results

Hemoglyph 0.1.0 with the PP-OCRv6 tiny models, compared with PaddleOCR 3.8.0 using the same models and settings. Measured on 30
and 31 December 2026 on one PC: Intel i7-13620H (6 fast and 4 slow cores), Windows 11, processor only. The logs are in
[evidence](evidence); they were made while the project was still called `ocr`, so some show that name.

## Accuracy

**Against the true text**, on 400 drawn pages with one column of clean or slightly blurred, noisy or slanted text
([log](evidence/true-text.txt)):

| Text | Characters | Hemoglyph, right | PaddleOCR, right |
|---|---|---|---|
| English | 14,943 | 99.95% | 99.95% |
| Other European languages | 13,127 | 99.30% | 99.30% |
| Chinese | 6,129 | 99.92% | 99.92% |
| Japanese | 8,578 | 54.86% | 54.86% |

Both gave the same text on all 400 pages. Japanese fails because the tiny models have no kana at all. Real photos are harder than these
pages, and no accuracy was measured on them.

**Against PaddleOCR's text**, on images that weren't used during development (logs for seeds
[1](evidence/same-text-seed-1.txt), [2](evidence/same-text-seed-2.txt), [3](evidence/same-text-seed-3.txt),
[4](evidence/same-text-seed-4.txt), [5](evidence/same-text-seed-5.txt)):

| Images | Lines | Same text | Same in every way |
|---|---|---|---|
| 1,500 generated: half drawn text, half altered photos | 21,592 | 21,589 | 1,492 images |
| 21 reference images, used during development | 550 | 550 | 21 images |

"Same in every way" includes every box corner on the same pixel. The altered photos come from the reference photos, so they aren't
fully independent of them.

In the 8 other images, 3 have one line read differently, 1 has an extra line found only by Hemoglyph, and 4 have only a corner in a
different place. The cause is rounding: a value lands on the other side of a threshold. All 8 were run again with the models in
64-bit precision. Hemoglyph matches that on 7 and ONNX Runtime on 1 (logs: [seeds 1 to 3](evidence/judged-in-64-bit.txt),
[seed 4](evidence/judged-in-64-bit-seed-4.txt)).

Everything above and in the next section is about the default model, `tiny`, and was measured with 0.1.0. In 0.2.0 it gave the same text
on 160 new pages, at the same speed. [The mixed model](#the-mixed-model) has its own section.

## Speed

Reading the 21 reference images with the models already loaded, image decoding included. Tools took turns, three rounds, median and
range ([log](evidence/speed.txt)):

| Tool | Time | Compared with Hemoglyph |
|---|---|---|
| **Hemoglyph, default (16 threads)** | **1,482 ms** (1,481 to 1,502) | |
| Hemoglyph, 6 threads | 1,718 ms (1,713 to 1,723) | 1.2x as long |
| PaddleOCR, ONNX Runtime, 6 threads, one line at a time: the fastest found | 3,392 ms (3,384 to 3,417) | 2.3x |
| PaddleOCR, ONNX Runtime, default settings | 5,944 ms (5,689 to 6,473) | 4.0x |
| PaddleOCR, PaddlePaddle, default settings | 9,820 ms (9,707 to 9,843) | 6.6x |

With the same 6 threads, Hemoglyph is 2.0 times as fast. A repeat the next day, one round, gave 2.5 and 8.3 times for the fastest and
default settings ([log](evidence/speed-repeat.txt)).

From launching the program to finished output, 7 runs each, and peak memory ([log](evidence/cold-start-and-memory.txt)):

| Image | Hemoglyph | PaddleOCR, ONNX Runtime | PaddleOCR, PaddlePaddle |
|---|---|---|---|
| tiny (1 line) | 28 ms, 28 MB | 1,408 ms, 192 MB | 2,247 ms, 350 MB |
| print-en (6 lines) | 58 ms, 45 MB | 1,421 ms, 235 MB | 2,624 ms, 446 MB |
| photo-zh-1 (71 lines) | 138 ms, 87 MB | 1,642 ms, 321 MB | 3,175 ms, 489 MB |
| photo-en-3 (long lines) | 427 ms, 194 MB | 2,309 ms, 439 MB | 6,695 ms, 649 MB |

All 21 images one after another take 268 MB at most.

### Where the speed comes from

The networks alone, median milliseconds (logs: [ONNX Runtime](evidence/models-onnx-runtime.txt), Hemoglyph with
[1](evidence/models-blood-1-thread.txt) and [6](evidence/models-blood-6-threads.txt) threads):

| Network and input | Hemoglyph, 1 thread | ONNX Runtime, 1 thread | Hemoglyph, 6 threads | ONNX Runtime, 6 threads |
|---|---|---|---|---|
| Detection, 736x1280 | 102.3 | 110.7 | 28.4 | 46.4 |
| Detection, 416x800 | 33.7 | 35.3 | 9.1 | 12.0 |
| Recognition, 48x320 | 4.13 | 3.90 | 2.24 | 1.58 |
| Recognition, 48x640 | 8.39 | 7.94 | 3.84 | 2.54 |

On one thread both are about equal. Hemoglyph gains by reading lines at the same time, by a detection network that uses threads
better, and by starting without Python. One line of text on several threads is slower than in ONNX Runtime.

## The mixed model

`--model mixed` finds lines with the same tiny network and reads them with PP-OCRv6 small. It is new in 0.2.0 and was measured on 31
December 2026 on the same PC. PaddleOCR used the same two networks with ONNX Runtime.

**Against the true text**, on 200 other pages of the same kind ([log](evidence/true-text-mixed.txt)):

| Text | Characters | Hemoglyph, right | PaddleOCR, right |
|---|---|---|---|
| English | 7,327 | 99.99% | 99.99% |
| Other European languages | 6,875 | 99.67% | 99.67% |
| Chinese | 2,974 | 99.97% | 99.97% |
| Japanese | 4,191 | 99.31% | 99.31% |

Both gave the same text on all 200 pages. They also gave the same text and the same corners in 100 generated images with 1,371 lines
([log](evidence/same-text-mixed-seed-6.txt)), and in the 21 reference images with 550 lines.

**Reading the 21 reference images** with the models loaded, median and range of three rounds ([log](evidence/speed-mixed.txt)):

| Tool | Time | Compared with Hemoglyph |
|---|---|---|
| **Hemoglyph, default (16 threads)** | **4,645 ms** (4,580 to 4,691) | |
| Hemoglyph, 6 threads | 5,392 ms (5,339 to 5,471) | 1.2x as long |
| PaddleOCR, ONNX Runtime, 6 threads, one line at a time | 8,214 ms (8,153 to 8,228) | 1.8x |

**From launch to finished output**, 5 runs each, and peak memory ([log](evidence/cold-start-and-memory-mixed.txt)):

| Image | Hemoglyph | PaddleOCR, ONNX Runtime |
|---|---|---|
| tiny (1 line) | 76 ms, 92 MB | 1,591 ms, 227 MB |
| print-en (6 lines) | 148 ms, 92 MB | 1,702 ms, 304 MB |
| photo-ja-1 (114 lines) | 648 ms, 213 MB | 2,619 ms, 564 MB |
| photo-en-3 (long lines) | 1,595 ms, 359 MB | 4,175 ms, 518 MB |

All 21 images one after another take 435 MB at most.

So `mixed` takes about three times as long as `tiny` on these images, and up to four times on long lines. The lead over PaddleOCR is
smaller than with `tiny`, because more of the time goes to the network's own arithmetic.

## What these results don't show

- **Other computers.** Everything was measured on one PC.
- **Faster than every OCR program.** Only PaddleOCR's Python package was compared. A C++ program with ONNX Runtime
  that also reads lines at the same time could be as fast or faster.
- **The best PaddleOCR can do.** There may be faster settings than those tried.
- **Better than PaddleOCR at reading.** With the same models, it makes the same mistakes.

## Repeat it

Install `tools/baseline/requirements.lock.txt` with Python 3.13, build `hemoglyph.exe`, and build `hemoglyph-check.exe` and
`hemoglyph-readbench.exe` from `dev/check/main.blood` and `dev/readbench/main.blood`.

```
python tools/baseline/get_images.py                then make_golden.py: the reference data
./hemoglyph-check.exe                              every step against PaddleOCR
python tools/baseline/truth.py 2026 400            against the true text
python tools/baseline/compare_new.py SEED COUNT    against PaddleOCR on generated images
python tools/baseline/judge.py --texts IMAGE...    in 64-bit precision
python tools/baseline/final.py warm 3              speed
python tools/baseline/final.py cold 7 IMAGE...     cold start and memory
```

For the mixed model, download it, set the environment variable `HEMOGLYPH_MODEL=mixed` for the Python scripts, and add `--model mixed`
to `hemoglyph-check.exe`. `judge.py` only works with the tiny model.
