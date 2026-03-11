"""Tests for prezi_grabber.py."""

import os
import struct
import zlib

import pytest

from prezi_grabber import extract_pres_id, grab_prezi, save_as_pdf, save_as_pngs


# ---------------------------------------------------------------------------
# Helper: create a minimal valid PNG in memory
# ---------------------------------------------------------------------------

def _make_png(width=2, height=2, color=(255, 0, 0)):
    """Return bytes for a minimal valid PNG image."""

    def _chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        return struct.pack(">I", len(data)) + c + crc

    header = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    ihdr = _chunk(b"IHDR", ihdr_data)

    raw_rows = b""
    for _ in range(height):
        raw_rows += b"\x00"  # filter byte
        for _ in range(width):
            raw_rows += bytes(color)
    idat = _chunk(b"IDAT", zlib.compress(raw_rows))
    iend = _chunk(b"IEND", b"")

    return header + ihdr + idat + iend


# ---------------------------------------------------------------------------
# Unit tests — extract_pres_id
# ---------------------------------------------------------------------------

def test_extract_pres_id_view_url():
    assert extract_pres_id("https://prezi.com/view/so6tka3x2fqe/") == "so6tka3x2fqe"


def test_extract_pres_id_p_url():
    assert extract_pres_id("https://prezi.com/p/abc123def456/title/") == "abc123def456"


def test_extract_pres_id_classic_url():
    assert extract_pres_id("https://prezi.com/abc123def456/my-presentation/") == "abc123def456"


def test_extract_pres_id_invalid():
    assert extract_pres_id("https://example.com/not-a-prezi") is None


# ---------------------------------------------------------------------------
# Unit tests — save_as_pdf
# ---------------------------------------------------------------------------

def test_save_as_pdf(tmp_path):
    slides = [_make_png(4, 4, (0, 0, 255)), _make_png(4, 4, (0, 255, 0))]
    out = tmp_path / "out.pdf"
    save_as_pdf(slides, str(out))
    assert out.exists()
    assert out.stat().st_size > 0
    # PDF magic bytes
    assert out.read_bytes()[:5] == b"%PDF-"


# ---------------------------------------------------------------------------
# Unit tests — save_as_pngs
# ---------------------------------------------------------------------------

def test_save_as_png(tmp_path):
    slides = [_make_png(), _make_png(), _make_png()]
    out_dir = tmp_path / "slides"
    out_dir.mkdir()
    paths = save_as_pngs(slides, str(out_dir))
    assert len(paths) == 3
    for i, p in enumerate(paths, start=1):
        assert os.path.basename(p) == f"slide_{i:02d}.png"
        assert os.path.getsize(p) > 0


def test_save_as_png_creates_dir(tmp_path):
    slides = [_make_png()]
    out_dir = tmp_path / "new" / "nested"
    assert not out_dir.exists()
    save_as_pngs(slides, str(out_dir))
    assert out_dir.exists()
    assert (out_dir / "slide_01.png").exists()


# ---------------------------------------------------------------------------
# Unit tests — grab_prezi validation
# ---------------------------------------------------------------------------

def test_grab_prezi_invalid_format():
    with pytest.raises(ValueError, match="Unsupported output format"):
        grab_prezi("https://prezi.com/view/abc123def456/", output_format="docx")


def test_grab_prezi_invalid_url():
    with pytest.raises(ValueError, match="Could not extract presentation ID"):
        grab_prezi("https://example.com/not-a-prezi", output_format="pdf")


# ---------------------------------------------------------------------------
# Integration tests — require network + Playwright (slow)
# ---------------------------------------------------------------------------

TEST_PREZI_URL = "https://prezi.com/p/so6tka3x2fqe/"


@pytest.mark.integration
def test_grab_prezi_pdf_e2e(tmp_path):
    result = grab_prezi(TEST_PREZI_URL, output_format="pdf", output_dir=str(tmp_path), max_slides=5)
    assert os.path.exists(result)
    assert os.path.getsize(result) > 0
    assert result.endswith(".pdf")


@pytest.mark.integration
def test_grab_prezi_png_e2e(tmp_path):
    results = grab_prezi(TEST_PREZI_URL, output_format="png", output_dir=str(tmp_path), max_slides=5)
    assert len(results) > 0
    for p in results:
        assert os.path.exists(p)
        assert p.endswith(".png")
