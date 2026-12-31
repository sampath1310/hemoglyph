# Hemoglyph

**Fast text recognition (OCR) for people, programs and AI agents, written entirely in
[Blood](https://github.com/anomalyco/blood).**

```
> hemoglyph read receipt.png
The quick brown fox jumps over the lazy dog.
Invoice No.20418-B Total: $1,284.50
```

- **One small program.** 2.2 MB, plus 6 MB of models (28 MB with the optional second one). No Python, no other libraries, no graphics card, no internet.
- **Fast.** 58 ms from launch to text for a simple page. PaddleOCR takes 1.4 to 2.6 seconds. With everything loaded, it is 2.3 times
  as fast as PaddleOCR at the fastest settings found. These figures are for the default model.
- **Two models.** `tiny` is the fast default. `mixed` reads Japanese too and makes fewer mistakes, but takes 3 to 4 times as long.
- **Made for agents.** Structured results, fixed error codes, a built-in [MCP](https://modelcontextprotocol.io) server that
  only reads the folders you allow, and a [skill](skills/hemoglyph/SKILL.md) that explains it all.
- **Same text as PaddleOCR** with the same models: 21,589 of 21,592 lines in 1,500 generated images.

![Speed compared with PaddleOCR](docs/speed.svg)

Measured on one PC, against PaddleOCR's Python package. [Results and how they were measured](docs/results.md).

This is an early (alpha) release. It is an independent project, not connected to or endorsed by PaddlePaddle.

## Install

You need Windows 11, a processor with AVX2 (almost any PC since 2015) and Blood 0.0.28. Other systems are untested.

```powershell
powershell -ExecutionPolicy Bypass -File tools/get-models.ps1   # downloads the default model and checks it
blood build cli/main.blood -o hemoglyph.exe --release
./hemoglyph.exe doctor                                          # checks that everything works
```

For Japanese or the best accuracy, get the mixed model as well (28 MB in all) by adding `-Model mixed` to the first command.

## Use

**From the command line**

```
hemoglyph read IMAGE... [--json] [--model tiny|mixed] [--models FOLDER]
```

**From an AI agent**, as an MCP server. Most agents accept a configuration like this, with full paths:

```json
{
  "mcpServers": {
    "hemoglyph": {
      "command": "C:/path/to/hemoglyph.exe",
      "args": ["mcp", "--allow", "C:/path/to/images"]
    }
  }
}
```

The agent can choose a model for each image. Add `"--model", "mixed"` to `args` to make that one the default.

**From a Blood program.** Add the package with permission to use threads, which is all it needs:

```blood
Dep { name: "hemoglyph", source: .Git { url: "https://github.com/sampath1310/hemoglyph.git", tag: "v0.2.0" }, caps: [.Scheduler] }
```

```blood
let ocr = hemoglyph.open(detection, recognition, characters)?   // the contents of three model files
let page = ocr.read(image_bytes)?
for line in page.lines { std.sys.Stdio.write_out("${line.text}\n")? }
```

The files are `inference.onnx` in `models/tiny_det`, and `inference.onnx` and `inference.yml` in `models/tiny_rec`, or in
`models/small_rec` for the mixed model.

The [skill](skills/hemoglyph/SKILL.md) has the JSON format, the error codes and advice on trusting results. It is written for agents
but useful to anyone.

## What it can read

| | |
|---|---|
| **Yes** | English, other languages in Latin letters, Chinese; printed or photographed; slanted up to 45 degrees; PNG, JPEG, WebP, BMP, TIFF, GIF |
| **With `--model mixed`** | Japanese. The tiny model doesn't know kana and gives wrong characters instead |
| **No** | Korean, Cyrillic, Arabic, Thai: neither model knows these characters. They come out wrong or are missing |
| **No** | Upside-down pages, curved text, tables, PDFs, and rotation stored in a photo's EXIF data |

Both models find lines with PP-OCRv6 tiny. `tiny` also reads them with PP-OCRv6 tiny, the quickest but least accurate, above all on
small or blurred text. `mixed` reads them with PP-OCRv6 small. [How they compare](docs/results.md#the-mixed-model).

## More

- [Results](docs/results.md): accuracy, speed, and what they don't show
- [Architecture](docs/architecture.md): the parts and how they fit together
- [AGENTS.md](AGENTS.md): how to change the code, and how proposed improvements are judged

## Credits and licence

[Apache License 2.0](LICENSE). Hemoglyph runs the PP-OCRv6 models trained by the PaddleOCR authors and follows PaddleOCR's
processing steps. Parts follow OpenCV and Clipper. [NOTICE](NOTICE) has the details.
