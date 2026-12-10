"""Regression tests for skills/og-image-gen/scripts/check_og.py.

Run from the plugin root: python3 -I -m unittest discover -s tests
"""

import importlib.util
import io
import struct
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_og", ROOT / "skills" / "og-image-gen" / "scripts" / "check_og.py")
check_og = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_og)


def png(width, height, rgba=None, filter_type=0):
    """Build a PNG. rgba=None gives RGB; otherwise every pixel uses that RGBA tuple."""
    ctype, pixel = (2, bytes((10, 10, 15))) if rgba is None else (6, bytes(rgba))
    row = bytes([filter_type]) + (pixel if filter_type == 0 else bytes(len(pixel))) * width
    if filter_type == 1 and rgba is not None:
        # Sub filter: first pixel literal, the rest zero deltas reproduce it.
        row = bytes([1]) + pixel + bytes(len(pixel) * (width - 1))
    raw = row * height

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0)
    return (check_og.PNG_SIGNATURE + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


GOOD_HTML = """<!doctype html><html><head>
<title>Pricing | Brand</title>
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#0a0a0f">
<meta property="og:title" content="Simple pricing for teams">
<meta property="og:description" content="Plans for every team size.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://brand.dev/pricing">
<meta property="og:site_name" content="Brand">
<meta property="og:image" content="https://brand.dev/og.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Brand logo above the words Simple pricing.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="Brand logo above the words Simple pricing.">
</head><body></body></html>"""


class CheckOgTests(unittest.TestCase):
    def run_check(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = check_og.main(list(argv))
        return code, out.getvalue()

    def write(self, directory, name, data):
        path = Path(directory) / name
        path.write_bytes(data) if isinstance(data, bytes) else path.write_text(data, encoding="utf-8")
        return str(path)

    def test_good_image_and_tags_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = self.write(tmp, "og.png", png(1200, 630))
            html = self.write(tmp, "index.html", GOOD_HTML)
            code, output = self.run_check("--image", image, "--html", html, "--site", "https://brand.dev")
        self.assertEqual(code, 0, output)
        self.assertIn("0 failed", output)

    def test_opaque_rgba_passes_and_transparent_rgba_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            solid = self.write(tmp, "solid.png", png(1200, 630, rgba=(1, 2, 3, 255), filter_type=1))
            clear = self.write(tmp, "clear.png", png(1200, 630, rgba=(1, 2, 3, 0)))
            code, output = self.run_check("--image", solid)
            self.assertEqual(code, 0)
            self.assertIn("PASS  image.opaque", output)
            code, output = self.run_check("--image", clear)
        self.assertEqual(code, 1)
        self.assertIn("transparent", output)

    def test_wrong_dimensions_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = self.write(tmp, "og.png", png(800, 800))
            code, output = self.run_check("--image", image)
            self.assertEqual(code, 1)
            self.assertIn("image.dimensions", output)
            code, _ = self.run_check("--image", self.write(tmp, "big.png", png(2400, 1260)), "--expect", "2400x1260")
        self.assertEqual(code, 0)

    def test_byte_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = self.write(tmp, "og.png", png(1200, 630))
            code, output = self.run_check("--image", image, "--target-bytes", "10", "--max-bytes", "100000")
            self.assertEqual(code, 0)
            self.assertIn("WARN  image.bytes", output)
            code, output = self.run_check("--image", image, "--target-bytes", "5", "--max-bytes", "10")
        self.assertEqual(code, 1)

    def test_tag_mismatches_fail(self):
        broken = (GOOD_HTML.replace('content="630"', 'content="600"')
                  .replace("https://brand.dev/og.png", "%VITE_SITE_URL%/og.png")
                  .replace("summary_large_image", "summary"))
        with tempfile.TemporaryDirectory() as tmp:
            image = self.write(tmp, "og.png", png(1200, 630))
            html = self.write(tmp, "index.html", broken)
            code, output = self.run_check("--image", image, "--html", html)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  tags.og:image: unresolved placeholder", output)
        self.assertIn("FAIL  tags.og:image:height", output)
        self.assertIn("FAIL  tags.twitter:card", output)

    def test_relative_and_http_image_urls_fail(self):
        for value in ("/og.png", "http://brand.dev/og.png"):
            with tempfile.TemporaryDirectory() as tmp:
                html = self.write(tmp, "index.html", GOOD_HTML.replace("https://brand.dev/og.png", value))
                code, output = self.run_check("--html", html)
            self.assertEqual(code, 1, value)
            self.assertIn("FAIL  tags.og:image", output)

    def test_site_name_in_title_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = self.write(tmp, "index.html", GOOD_HTML.replace("Simple pricing for teams", "Brand | Pricing"))
            code, output = self.run_check("--html", html)
        self.assertEqual(code, 0)
        self.assertIn("WARN  tags.og:title: contains the site name", output)

    def test_jpeg_header_is_read(self):
        sof = b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", 630, 1200) + b"\x03" + b"\x00" * 9
        data = b"\xff\xd8" + b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + sof + b"\xff\xd9"
        info = check_og.image_info(data)
        self.assertEqual((info["format"], info["width"], info["height"]), ("jpeg", 1200, 630))


if __name__ == "__main__":
    unittest.main()
