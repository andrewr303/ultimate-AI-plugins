#!/usr/bin/env python3
"""Check a share image file and the Open Graph / X card tags that publish it.

Standard library only. Examples:
  python3 -I check_og.py --image public/og.png
  python3 -I check_og.py --image public/og.png --html dist/index.html --site https://example.com
  python3 -I check_og.py --url http://localhost:4173/ --fetch-image --image public/og.png
Exit status: 0 when no check failed, 1 when one did, 2 on a usage error.
"""

import argparse
import json
import re
import struct
import sys
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PLACEHOLDER = re.compile(r"%[A-Z0-9_]+%|\{\{.*?\}\}|\$\{.*?\}|SITE-DOMAIN|example\.com", re.I)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, check, detail):
        self.items.append({"level": level, "check": check, "detail": detail})

    def ok(self, check, detail):
        self.add("pass", check, detail)

    def warn(self, check, detail):
        self.add("warn", check, detail)

    def fail(self, check, detail):
        self.add("fail", check, detail)

    @property
    def failed(self):
        return any(item["level"] == "fail" for item in self.items)


# ---------------------------------------------------------------- image file

def png_info(data):
    pos, chunks, idat = 8, [], []
    width = height = depth = ctype = interlace = None
    has_trns = animated = False
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        chunks.append(kind.decode("latin-1"))
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"tRNS":
            has_trns = True
        elif kind == b"acTL":
            animated = True
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if width is None:
        raise ValueError("PNG has no IHDR chunk")
    info = {"format": "png", "width": width, "height": height, "bit_depth": depth,
            "color_type": ctype, "animated": animated,
            "color_profile": next((c for c in chunks if c in ("sRGB", "iCCP", "cICP")), None)}
    if ctype in (4, 6):
        info["opaque"] = png_alpha_opaque(b"".join(idat), width, height, depth, ctype, interlace)
    else:
        info["opaque"] = not has_trns
    return info


def png_alpha_opaque(compressed, width, height, depth, ctype, interlace):
    """Return True when every alpha sample is at its maximum, None if undecidable."""
    if interlace or depth not in (8, 16):
        return None
    channels = 2 if ctype == 4 else 4
    bpp = channels * depth // 8
    stride = width * bpp
    raw = zlib.decompress(compressed)
    prev = bytearray(stride)
    max_alpha = 255 if depth == 8 else 65535
    pos = 0
    for _ in range(height):
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for i in range(stride):
            left = line[i - bpp] if i >= bpp else 0
            up = prev[i]
            if ftype == 1:
                line[i] = (line[i] + left) & 0xFF
            elif ftype == 2:
                line[i] = (line[i] + up) & 0xFF
            elif ftype == 3:
                line[i] = (line[i] + ((left + up) >> 1)) & 0xFF
            elif ftype == 4:
                upleft = prev[i - bpp] if i >= bpp else 0
                p = left + up - upleft
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - upleft)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else upleft)
                line[i] = (line[i] + pred) & 0xFF
        sample = depth // 8
        for px in range(width):
            offset = px * bpp + (channels - 1) * sample
            alpha = line[offset] if sample == 1 else (line[offset] << 8 | line[offset + 1])
            if alpha != max_alpha:
                return False
        prev = line
    return True


def jpeg_info(data):
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return {"format": "jpeg", "width": width, "height": height, "opaque": True,
                    "animated": False, "progressive": marker == 0xC2}
        pos += 2 + length
    raise ValueError("JPEG has no frame header")


def webp_info(data):
    kind = data[12:16]
    animated = False
    if kind == b"VP8X":
        flags = data[20]
        animated = bool(flags & 0x02)
        width = 1 + int.from_bytes(data[24:27], "little")
        height = 1 + int.from_bytes(data[27:30], "little")
        return {"format": "webp", "width": width, "height": height,
                "opaque": not bool(flags & 0x10), "animated": animated}
    if kind == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        return {"format": "webp", "width": (bits & 0x3FFF) + 1, "height": ((bits >> 14) & 0x3FFF) + 1,
                "opaque": not bool((bits >> 28) & 1), "animated": False}
    if kind == b"VP8 ":
        width, height = struct.unpack("<HH", data[26:30])
        return {"format": "webp", "width": width & 0x3FFF, "height": height & 0x3FFF,
                "opaque": True, "animated": False}
    raise ValueError("unrecognized WebP chunk")


def image_info(data):
    if data.startswith(PNG_SIGNATURE):
        return png_info(data)
    if data[:3] == b"\xff\xd8\xff":
        return jpeg_info(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return webp_info(data)
    if data[:6] in (b"GIF87a", b"GIF89a"):
        width, height = struct.unpack("<HH", data[6:10])
        return {"format": "gif", "width": width, "height": height, "opaque": None,
                "animated": data.count(b"\x21\xf9\x04") > 1}
    raise ValueError("not a PNG, JPEG, WebP or GIF file")


def check_image(report, data, label, args):
    try:
        info = image_info(data)
    except (ValueError, struct.error, zlib.error) as error:
        report.fail("image.format", f"{label}: {error}")
        return None
    info["bytes"] = len(data)
    w, h = info["width"], info["height"]
    report.ok("image.read", f"{label}: {info['format'].upper()} {w}x{h}, {len(data):,} bytes")
    if info["format"] not in ("png", "jpeg"):
        report.warn("image.format", f"{info['format']} is not supported by every preview client; PNG or JPEG is safest")
    if args.expect:
        ew, eh = args.expect
        if (w, h) != (ew, eh):
            report.fail("image.dimensions", f"{w}x{h}, expected {ew}x{eh}")
        else:
            report.ok("image.dimensions", f"{w}x{h} as expected")
    else:
        ratio = w / h if h else 0
        if w < 1200 or abs(ratio - 1.905) > 0.06:
            report.fail("image.dimensions", f"{w}x{h} (ratio {ratio:.3f}); use at least 1200 wide at about 1.91:1")
        else:
            report.ok("image.dimensions", f"{w}x{h} (ratio {ratio:.3f})")
    if len(data) > args.max_bytes:
        report.fail("image.bytes", f"{len(data):,} bytes is over the {args.max_bytes:,} byte ceiling")
    elif len(data) > args.target_bytes:
        report.warn("image.bytes", f"{len(data):,} bytes is over the {args.target_bytes:,} byte target "
                    "(some WhatsApp clients drop larger previews)")
    else:
        report.ok("image.bytes", f"{len(data):,} bytes within the {args.target_bytes:,} byte target")
    if info.get("opaque") is False:
        report.fail("image.opaque", "image has transparent pixels; flatten onto an opaque background")
    elif info.get("opaque") is None:
        report.warn("image.opaque", "could not confirm the image is opaque")
    else:
        report.ok("image.opaque", "opaque")
    if info.get("animated"):
        report.fail("image.animated", "animated image; most link previews show only a still frame")
    if info["format"] == "png" and info.get("bit_depth") == 16:
        report.warn("image.bit_depth", "16-bit PNG; 8-bit is smaller and renders the same in previews")
    return info


# ---------------------------------------------------------------- HTML tags

class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = []
        self.links = []
        self.title = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                self.meta.append((key.strip().lower(), a.get("content", "")))
        elif tag == "link":
            self.links.append(a)
        elif tag == "title":
            self._in_title = True
            self.title = ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def values(meta, key):
    return [content for k, content in meta if k == key]


def first(meta, key):
    found = values(meta, key)
    return found[0] if found else None


def check_url_value(report, check, value, site, allow_local):
    parsed = urllib.parse.urlparse(value)
    if PLACEHOLDER.search(value):
        report.fail(check, f"unresolved placeholder in {value!r}")
        return
    if not parsed.scheme or not parsed.netloc:
        report.fail(check, f"{value!r} is not an absolute URL")
        return
    local = parsed.hostname in LOCAL_HOSTS
    if parsed.scheme != "https" and not (local and allow_local):
        report.fail(check, f"{value!r} is not https")
        return
    if local and not allow_local:
        report.fail(check, f"{value!r} points at a local host")
        return
    if site and not value.startswith(site.rstrip("/") + "/") and value.rstrip("/") != site.rstrip("/"):
        report.warn(check, f"{value!r} is not on {site}")
        return
    report.ok(check, value)


def check_tags(report, html, image_info_value, args):
    parser = MetaParser()
    parser.feed(html)
    meta = parser.meta
    allow_local = bool(args.url and urllib.parse.urlparse(args.url).hostname in LOCAL_HOSTS)

    images = values(meta, "og:image")
    if not images:
        report.fail("tags.og:image", "missing")
        return meta
    if len(images) > 1:
        report.warn("tags.og:image", f"{len(images)} og:image tags; most clients use the first")
    og_image = images[0]
    check_url_value(report, "tags.og:image", og_image, args.site, allow_local)

    for key in ("og:image:width", "og:image:height"):
        value = first(meta, key)
        if value is None:
            report.fail(f"tags.{key}", "missing")
        elif image_info_value:
            actual = image_info_value["width" if key.endswith("width") else "height"]
            if value.strip() != str(actual):
                report.fail(f"tags.{key}", f"{value!r} but the image is {actual}")
            else:
                report.ok(f"tags.{key}", value)
        else:
            report.ok(f"tags.{key}", f"{value} (no image given to compare)")

    declared_type = first(meta, "og:image:type")
    if declared_type is None:
        report.warn("tags.og:image:type", "missing")
    elif image_info_value and declared_type.strip() != f"image/{image_info_value['format']}":
        report.fail("tags.og:image:type", f"{declared_type!r} but the image is {image_info_value['format']}")
    else:
        report.ok("tags.og:image:type", declared_type)

    for key in ("og:image:alt", "twitter:image:alt"):
        alt = first(meta, key)
        if not alt or not alt.strip():
            (report.fail if key == "og:image:alt" else report.warn)(f"tags.{key}", "missing or empty")
        elif len(alt) > 420:
            report.warn(f"tags.{key}", f"{len(alt)} characters; X accepts at most 420")
        else:
            report.ok(f"tags.{key}", alt)

    card = first(meta, "twitter:card")
    if card != "summary_large_image":
        report.fail("tags.twitter:card", f"{card!r}; use summary_large_image for a large image card")
    else:
        report.ok("tags.twitter:card", card)

    tw_image = first(meta, "twitter:image")
    if tw_image is not None and tw_image != og_image:
        report.warn("tags.twitter:image", f"{tw_image!r} differs from og:image")

    for key in ("og:title", "og:url", "og:site_name", "og:type", "og:description"):
        value = first(meta, key)
        if not value:
            report.warn(f"tags.{key}", "missing")
        elif PLACEHOLDER.search(value):
            report.fail(f"tags.{key}", f"unresolved placeholder in {value!r}")
        else:
            report.ok(f"tags.{key}", value)
    og_url = first(meta, "og:url")
    if og_url and not PLACEHOLDER.search(og_url):
        check_url_value(report, "tags.og:url", og_url, args.site, allow_local)

    title, site_name = first(meta, "og:title"), first(meta, "og:site_name")
    if title and site_name and site_name.lower() in title.lower():
        report.warn("tags.og:title", "contains the site name; Apple advises keeping it in og:site_name only")

    if not any("apple-touch-icon" in link.get("rel", "") for link in parser.links):
        report.warn("tags.icons", "no apple-touch-icon link; Messages falls back to the favicon")
    if first(meta, "theme-color") is None:
        report.warn("tags.theme-color", "missing (Discord uses it as the embed accent)")
    return meta


# ---------------------------------------------------------------- main

def fetch(url, user_agent, limit=12_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.status, response.headers.get("Content-Type", ""), response.read(limit)


def parse_size(text):
    match = re.fullmatch(r"(\d+)x(\d+)", text or "")
    if not match:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, for example 1200x630")
    return int(match.group(1)), int(match.group(2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--image", type=Path, help="local image file to check")
    parser.add_argument("--html", type=Path, help="built HTML file whose tags to check")
    parser.add_argument("--url", help="page URL to fetch and check (local preview server or live site)")
    parser.add_argument("--fetch-image", action="store_true", help="with --url, also fetch og:image and check it")
    parser.add_argument("--site", help="production origin, for example https://example.com")
    parser.add_argument("--expect", type=parse_size, help="exact pixel size, for example 1200x630")
    parser.add_argument("--target-bytes", type=int, default=300_000)
    parser.add_argument("--max-bytes", type=int, default=600_000)
    parser.add_argument("--user-agent", default="og-image-gen-check/1.0")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    if not (args.image or args.html or args.url):
        parser.error("give --image, --html or --url")
    if args.html and args.url:
        parser.error("give --html or --url, not both")
    if args.site:
        args.site = args.site.rstrip("/")

    report = Report()
    info = None
    if args.image:
        if not args.image.is_file():
            report.fail("image.file", f"{args.image} does not exist")
        else:
            info = check_image(report, args.image.read_bytes(), str(args.image), args)

    html = None
    if args.html:
        if not args.html.is_file():
            report.fail("html.file", f"{args.html} does not exist")
        else:
            html = args.html.read_text(encoding="utf-8", errors="replace")
    elif args.url:
        try:
            status, ctype, body = fetch(args.url, args.user_agent)
            if status >= 400 or "html" not in ctype:
                report.fail("html.fetch", f"{args.url} answered {status} {ctype}")
            else:
                report.ok("html.fetch", f"{args.url} answered {status}")
                html = body.decode("utf-8", errors="replace")
        except OSError as error:
            report.fail("html.fetch", f"{args.url}: {error}")

    if html is not None:
        meta = check_tags(report, html, info, args)
        og_image = first(meta, "og:image")
        if args.fetch_image and og_image and not PLACEHOLDER.search(og_image):
            target = urllib.parse.urljoin(args.url or "", og_image)
            try:
                status, ctype, body = fetch(target, args.user_agent)
                if status >= 400 or not ctype.startswith("image/"):
                    report.fail("image.fetch", f"{target} answered {status} {ctype}")
                else:
                    report.ok("image.fetch", f"{target} answered {status} {ctype}")
                    fetched = check_image(report, body, target, args)
                    if info and fetched and (fetched["width"], fetched["height"], fetched["bytes"]) != (
                            info["width"], info["height"], info["bytes"]):
                        report.warn("image.fetch", "served image differs from --image (stale deploy or cache?)")
            except OSError as error:
                report.fail("image.fetch", f"{target}: {error}")

    if args.json:
        print(json.dumps({"failed": report.failed, "items": report.items}, indent=2))
    else:
        marks = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
        for item in report.items:
            print(f"{marks[item['level']]}  {item['check']}: {item['detail']}")
        counts = {level: sum(1 for i in report.items if i["level"] == level) for level in marks}
        print(f"\n{counts['fail']} failed, {counts['warn']} warnings, {counts['pass']} passed")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
