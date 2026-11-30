"""Rafik's talk-screen face: room, person and expression overlays line up with the picture and are wired in."""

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
    overlays = [f"rafik-listen-{o}.png" for o in ("blink", "brows", "look-left", "look-right", "look-up")]
    overlays += [f"rafik-mouth-{v}.png" for v in ("rest", "cons", "e", "a", "o", "u", "fv", "mbp")]   # one per sound group
    for name in overlays:
        assert f"/static/img/{name}" in html, name
        size, colour = _png_size((STATIC / "img" / name).read_bytes())
        assert size == base and colour == 6, name   # same size with alpha, so object-fit keeps them aligned
    assert _jpeg_size((STATIC / "img" / "rafik-listen-room.jpg").read_bytes()) == base
    person = (STATIC / "img" / "rafik-listen-person.webp").read_bytes()
    assert person[:4] == b"RIFF" and person[8:12] == b"WEBP"
    assert "rafik-listen-person.webp" in html and "/static/img/rafik-listen.jpg" in html   # falls back to the full picture
    assert "/static/avatar-motion.js" in html
    js = (STATIC / "avatar-motion.js").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in js and "speaking" in js
    assert "mozCaptureStream" not in js.replace("not Firefox's mozCaptureStream", "")   # Firefox's version mutes the voice
    assert "createMediaElementSource" not in js                                      # never reroute the voice itself
