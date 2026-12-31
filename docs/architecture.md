# Architecture

Three packages in one workspace. Only the first is needed to use Hemoglyph from another Blood program.

| Package | Folder | May use | Purpose |
|---|---|---|---|
| `hemoglyph` | the top folder | threads only | The library: bytes in, text out |
| `hemoglyph.cli` | `cli/` | files, input and output, threads | The command and the MCP server |
| `hemoglyph.dev` | `dev/` | everything | Programs that check and time the library |

They are separate because Blood refuses to fetch a library that contains a program which starts threads. It also means
that a program using the library knows it can't read files or send anything anywhere.

## The path of an image

```
bytes ─ vision ──── decode to pixels
         │
        reading ─── find:  resize ─ detection network ─ map of text ─ outlines ─ boxes, top to bottom
         │
        reading ─── read:  for each box: cut out and straighten ─ recognition network ─ best character per step ─ text
         │
        Page ────── lines, each with text, score and four corners
```

Lines are read at the same time, one per thread, longest first. With eight lines or fewer, idle threads help inside a line.

## The parts

| Folder | Does | Depends on |
|---|---|---|
| `hemoglyph.blood` | The public interface: `open`, `Ocr.read`, `Error` | `reading`, `onnx`, `vision` |
| `reading/` | Finds boxes, reads lines, turns network output into text | `engine`, `vision` |
| `engine/` | Prepares and runs a network | `onnx`, `nn` |
| `nn/ref/` | Every operation in its plainest form, to check the fast ones against | |
| `nn/fast/` | The same operations with AVX2 and threads | |
| `onnx/` | Reads a model file into a graph | |
| `vision/` | Decoding, resizing, outlines, rectangles, filling, straightening | |
| `testkit/` | Reads reference data and compares results, for the tests | |
| `evolve/` | Judges proposed improvements (Python) | the built command |
| `tools/baseline/` | Creates reference data and compares with PaddleOCR (Python) | PaddleOCR |

## How the engine is fast

- **Layers are merged** when a model is loaded: convolution, bias, normalisation, activation and addition become one
  step, so data is touched while it is still in the processor's fast memory.
- **Channels are stored last**, in groups of eight, which is what one AVX2 instruction handles.
- **Memory is planned once per image size** and reused. Steps work in place where they can.
- **Only the winner is kept** at the last step of recognition, not a share for each of 6,906 characters (18,710 in the mixed model).
- **Known patterns become one step.** The mixed model's attention and layer normalisation are spread over many small operations in the
  file. The engine recognises them and runs each as one.

## Where it can grow

Each of these is a single place, so that a change stays small:

| Change | Place |
|---|---|
| Other models with the same operations | `Model` and `load` in `cli/read.blood` name the files, `tools/get-models.ps1` downloads them; `hemoglyph.open` takes any detection and recognition pair |
| A new network operation | A plain version, a fast version and a case in `engine/build.blood` |
| Another way to decide what is a line | `boxes` in `reading/detect.blood` |
| Another processor | `nn/fast/` only |
| Another way in, such as HTTP | A new file in `cli/` that calls `read_file` |

An operation that isn't supported is reported by name when the model is loaded, not while reading.
