#!/usr/bin/env python3
"""Capture Prezi presentations as PDF or individual PNG slides."""

import argparse
import hashlib
import os
import re
import time

import img2pdf
from playwright.sync_api import sync_playwright


def extract_pres_id(url):
    """Extract the presentation ID from a Prezi URL.

    Supports:
      - https://prezi.com/view/<id>/
      - https://prezi.com/p/<id>/title/
      - https://prezi.com/<id>/title/
    Returns the ID string, or None if no match.
    """
    match = re.search(r"prezi\.com/(?:view/|p/)?([A-Za-z0-9_-]+)", url)
    return match.group(1) if match else None


def capture_slides(page, max_slides, wait_time):
    """Navigate through presentation and capture each unique slide."""
    slides = []

    # Capture first slide
    time.sleep(wait_time)
    img = page.screenshot()
    slides.append(img)
    first_hash = hashlib.md5(img).hexdigest()
    prev_hash = first_hash
    print(f"  Slide 1 captured")

    for i in range(1, max_slides):
        page.keyboard.press("ArrowRight")
        time.sleep(wait_time)

        img = page.screenshot()
        h = hashlib.md5(img).hexdigest()

        # Same as previous slide means no more forward navigation
        if h == prev_hash:
            print(f"  No new slide after {len(slides)} — done.")
            break

        # Same as first slide means we looped back to the start
        if h == first_hash and i > 1:
            print(f"  Looped back to slide 1 — done.")
            break

        slides.append(img)
        prev_hash = h
        print(f"  Slide {len(slides)} captured")

    return slides


def download_presentation(url, wait_time, max_slides):
    """Launch a headless browser, load the Prezi, and capture slides as PNG bytes."""
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader"],
        )
        page = browser.new_page(viewport={"width": 1920, "height": 1080})

        print(f"Loading {url}")
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(8)

        # Dismiss cookie banner if present
        try:
            page.locator("button:has-text('Accept Cookies')").click(timeout=3000)
            time.sleep(1)
        except Exception:
            pass

        # Click the play/present button in the center overlay
        play_btn = page.locator(".viewer-common-info-overlay-button-filled")
        if play_btn.is_visible(timeout=5000):
            play_btn.click()
            print("Entered presentation mode")
            time.sleep(5)
        else:
            print("Could not find play button — trying to proceed anyway")

        # Check that the viewer canvas loaded
        canvases = page.query_selector_all("canvas")
        if not canvases:
            browser.close()
            raise RuntimeError("WebGL viewer did not load — no canvas found")

        print("Capturing slides...")
        slides = capture_slides(page, max_slides, wait_time)
        browser.close()

    return slides


def save_as_pdf(slides, path):
    """Write a list of PNG byte buffers as a single PDF file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(img2pdf.convert(slides))
    return path


def save_as_pngs(slides, directory):
    """Write a list of PNG byte buffers as numbered PNG files in a directory."""
    os.makedirs(directory, exist_ok=True)
    paths = []
    for i, data in enumerate(slides, start=1):
        p = os.path.join(directory, f"slide_{i:02d}.png")
        with open(p, "wb") as f:
            f.write(data)
        paths.append(p)
    return paths


def grab_prezi(url, output_format="pdf", output_dir=".", wait=3.0, max_slides=100):
    """Capture a Prezi presentation and save it as PDF or PNGs.

    Args:
        url: Prezi presentation URL.
        output_format: "pdf" or "png".
        output_dir: Directory to write output files.
        wait: Seconds to wait between slides for animation.
        max_slides: Maximum number of slides to capture.

    Returns:
        str for PDF (file path) or list[str] for PNG (file paths).

    Raises:
        ValueError: If output_format is not "pdf" or "png".
        ValueError: If the URL doesn't contain a valid Prezi presentation ID.
    """
    if output_format not in ("pdf", "png"):
        raise ValueError(f"Unsupported output format: {output_format!r} (use 'pdf' or 'png')")

    pres_id = extract_pres_id(url)
    if not pres_id:
        raise ValueError(f"Could not extract presentation ID from URL: {url}")

    slides = download_presentation(url, wait, max_slides)
    if not slides:
        raise RuntimeError("No slides captured")

    if output_format == "pdf":
        path = os.path.join(output_dir, f"{pres_id}.pdf")
        save_as_pdf(slides, path)
        print(f"\nSaved {len(slides)} slides to {path}")
        return path
    else:
        directory = os.path.join(output_dir, pres_id)
        paths = save_as_pngs(slides, directory)
        print(f"\nSaved {len(slides)} slides to {directory}/")
        return paths


def main():
    parser = argparse.ArgumentParser(description="Capture Prezi presentations as PDF or PNG slides")
    parser.add_argument("--url", "-u", required=True, help="Prezi presentation URL")
    parser.add_argument(
        "--format", "-f",
        choices=["pdf", "png"],
        default="pdf",
        help="Output format (default: pdf)",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default=".",
        help="Output directory (default: current directory)",
    )
    parser.add_argument(
        "--wait", "-w",
        type=float,
        default=3.0,
        help="Seconds to wait between slides for animation (default: 3)",
    )
    parser.add_argument(
        "--max-slides", "-m",
        type=int,
        default=100,
        help="Maximum number of slides to capture (default: 100)",
    )
    args = parser.parse_args()

    grab_prezi(
        url=args.url,
        output_format=args.format,
        output_dir=args.output_dir,
        wait=args.wait,
        max_slides=args.max_slides,
    )


if __name__ == "__main__":
    main()
