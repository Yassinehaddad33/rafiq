"""Rafik's talk-screen face: the blink and mouth overlays line up with the picture and are wired in."""

import struct
from pathlib import Path

STATIC = Path("app/static")


def _png_size(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    w, h, _depth, colour = struct.unpack(">IIBB", data[16:26])
    return (w, h), colour


def _jpeg_size(data):
    i = 2
    while i < len(data):
        marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return (w, h)
        i += 2 + length
    raise AssertionError("no JPEG size found")


def test_overlays_match_the_picture_and_are_loaded():
    html = (STATIC / "patient.html").read_text(encoding="utf-8")
    base = _jpeg_size((STATIC / "img" / "rafik-listen.jpg").read_bytes())
    for name in ("rafik-listen-blink.png", "rafik-listen-talk1.png", "rafik-listen-talk2.png"):
        assert f"/static/img/{name}" in html, name
        size, colour = _png_size((STATIC / "img" / name).read_bytes())
        assert size == base and colour == 6, name   # same size with alpha, so object-fit keeps them aligned
    assert "/static/avatar-motion.js" in html
    js = (STATIC / "avatar-motion.js").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in js and "speaking" in js
