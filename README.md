# prezi-grabber

Capture Prezi presentations as PDF or individual PNG slides using a headless browser.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Usage

### Save as PDF (default)

```bash
python3 prezi_grabber.py -u "https://prezi.com/p/so6tka3x2fqe/"
```

### Save as individual PNGs

```bash
python3 prezi_grabber.py -u "https://prezi.com/p/so6tka3x2fqe/" -f png
```

### Specify output directory

```bash
python3 prezi_grabber.py -u "https://prezi.com/p/so6tka3x2fqe/" -f pdf -o ./output
```

### All options

```
usage: prezi_grabber.py [-h] --url URL [--format {pdf,png}] [--output-dir OUTPUT_DIR]
                        [--wait WAIT] [--max-slides MAX_SLIDES]

  -u, --url           Prezi presentation URL (required)
  -f, --format        Output format: pdf or png (default: pdf)
  -o, --output-dir    Output directory (default: current directory)
  -w, --wait          Seconds to wait between slides (default: 3)
  -m, --max-slides    Maximum slides to capture (default: 100)
```

### As a library

```python
from prezi_grabber import grab_prezi

# Save as PDF
pdf_path = grab_prezi("https://prezi.com/view/PRES_ID/", output_format="pdf", output_dir="./out")

# Save as PNGs
png_paths = grab_prezi("https://prezi.com/view/PRES_ID/", output_format="png", output_dir="./out")
```

## Running tests

```bash
# Unit tests (fast, no network)
pytest test_prezi_grabber.py -k "not integration"

# Integration tests (requires network + Playwright)
pytest test_prezi_grabber.py -m integration
```
