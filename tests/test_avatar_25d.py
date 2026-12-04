"""Rafiq, the 2.5D companion: art layers present and consistent, wired into the patient app, safe
with audio, calm during safety messages, translated, and the editor's data checked in Node."""
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "app" / "static"
AV = STATIC / "avatar"
ART = AV / "art"


def _read(p):
    return (p if isinstance(p, Path) else STATIC / p).read_text(encoding="utf-8")


def _webp_size(path):
    data = path.read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", path.name
    chunk = data[12:16]
    if chunk == b"VP8X":
        return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
    if chunk == b"VP8L":
        b = data[21:25]
        return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
    w, h = struct.unpack("<HH", data[26:30])
    return w & 0x3FFF, h & 0x3FFF


def _catalog_outfits(char):
    src = _read(AV / "catalog.js")
    block = re.search(rf"  {char}: \[(.*?)\n  \]", src, re.S).group(1)
    return re.findall(r'id: "(\w+)"', block), re.findall(r'id: "(\w+)", cat: "\w+", label: "[^"]+", gestures: \[([^\]]+)\]', block)


@pytest.mark.parametrize("char", ["male", "female"])
def test_every_choice_has_its_layers_all_the_same_size(char):
    manifest = json.loads((ART / char / "manifest.json").read_text(encoding="utf-8"))
    size = tuple(manifest["size"])
    outfits, with_poses = _catalog_outfits(char)
    expressions = re.findall(r'head: "(\w+)"', _read(AV / "catalog.js"))
    files = [f"body_{o}" for o in outfits] + [f"mask_{o}" for o in outfits] + [f"head_{h}" for h in set(expressions) | {"smile", "blink", "ah", "oh", "ee"}]
    if char == "female":
        files += [f"headmask_{h}" for h in set(expressions) | {"blink", "oh", "ee"}]
    for outfit, poses in with_poses:
        for p in re.findall(r'"(\w+)"', poses):
            files += [f"gesture_{outfit}_{p}", f"gmask_{outfit}_{p}"]
    for f in files:
        path = ART / char / f"{f}.webp"
        assert path.exists(), f"{char}/{f}"
        assert _webp_size(path) == size, f"{char}/{f}: every layer must line up with the others"
    # every cell matched the reference strongly when it was aligned
    assert all(score >= 0.6 for _, score in manifest["alignment"].values()), manifest["alignment"]


def test_art_is_small_enough_for_phones():
    total = sum(p.stat().st_size for p in ART.rglob("*.webp"))
    assert total < 6_000_000, total
    assert not list(AV.glob("models/*")), "the rejected 3D models are gone"
    assert not (STATIC / "vendor").exists(), "no 3D libraries are shipped any more"


def test_patient_page_loads_the_companion_and_keeps_the_photo_fallback():
    html = _read("patient.html")
    assert 'type="importmap"' not in html
    for src in ("/static/avatar/index.js", "/static/avatar/studio.js"):
        assert f'<script type="module" src="{src}' in html
    assert html.index("/static/avatar/voice-sync.js") < html.index("/static/patient.js") < html.index("/static/avatar-motion.js")
    for el in ("avHomeHost", "avTalkHost", "avStudioHost", "avApply", "avReset", "avChars", "avBack"):
        assert f'id="{el}"' in html, el
    for t in ("clothes", "accessories", "colors", "expressions", "actions"):
        assert f'data-tab-av="{t}"' in html, t
    assert 'class="face"' in html and "rafik-listen-person.webp" in html


def test_art_is_served(client):
    r = client.get("/static/avatar/art/male/head_smile.webp")
    assert r.status_code == 200 and r.content[8:12] == b"WEBP"
    assert client.get("/static/avatar/art/female/manifest.json").status_code == 200


def test_lip_sync_never_reroutes_the_voice():
    vs = _read(AV / "voice-sync.js")
    assert "captureStream" in vs and "createMediaElementSource" not in vs
    assert "mozCaptureStream" not in vs.replace("not Firefox's mozCaptureStream", "")
    idx = _read(AV / "index.js")
    assert "RafikVoiceSync" in idx and "createMediaElementSource" not in idx
    heads = dict(re.findall(r'(\w+): "([\w-]+)"', re.search(r"HEADS_BY_VISEME = \{([^}]*)\}", idx).group(1)))
    assert set(heads) == {"rest", "mbp", "a", "o", "u", "e", "cons", "fv"}
    for ch in ("male", "female"):
        for head in heads.values():   # every mouth shape has a drawn head (and the hijab recolouring mask)
            assert (AV / "art" / ch / f"head_{head}.webp").exists(), (ch, head)
            if ch == "female":
                assert (AV / "art" / ch / f"headmask_{head}.webp").exists(), (ch, head)


def test_calm_during_safety_messages_and_reduced_motion():
    idx = _read(AV / "index.js")
    assert 'this.mood === "concern"' in idx and '"concerned"' in idx
    assert '!["nod", "heart"].includes(name)' in idx                      # no playful gestures then
    assert "prefers-reduced-motion" in idx
    pj = _read("patient.js")
    assert 'AV("setMood", r.escalation ? "concern" : "warm")' in pj


def test_call_flow_drives_the_companion():
    pj = _read("patient.js")
    for needle in ('AV("show", view)', 'AV("play", "greet")', 'AV("play", "goodbye")', "avatarState()", "companion: persona()", 'AV("setUser", ME.id)'):
        assert needle in pj, needle
    assert "const AV = (method, ...args) => { const A = window.RafikAvatar; return A && typeof A[method]" in pj


def test_every_label_in_the_editor_has_a_derja_translation():
    i18n = _read("i18n.js")
    labels = set(re.findall(r'label: "([^"]+)"', _read(AV / "catalog.js")))
    st = _read(AV / "studio.js")
    labels |= set(re.findall(r'section\("[^"]+", "[^"]+", "([^"]+)"', st))
    labels |= {"Clothes", "Accessories", "Colors", "Expressions", "Actions", "Reset", "Apply changes", "Keep your changes?", "Leave without saving"}
    missing = sorted(lab for lab in labels if f'"{lab}":' not in i18n)
    assert not missing, missing


def test_art_sources_and_provenance_are_documented():
    readme = (ROOT / "design" / "avatar25d" / "README.md").read_text(encoding="utf-8")
    for needle in ("Figma", "gemini-3.1-flash-image", "build_avatar25d.py", "male_core.png", "female_core.png"):
        assert needle in readme, needle
    for sheet in re.findall(r"`(\w+\.png)`", readme):
        assert (ROOT / "design" / "avatar25d" / "sheets" / sheet).exists(), sheet
    for f in AV.glob("*.js"):
        assert not re.search(r"https?://(?!www\.w3\.org)", f.read_text(encoding="utf-8")), f.name   # nothing fetched from the internet


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_editor_data_in_node():
    r = subprocess.run(["node", str(ROOT / "tests" / "js" / "avatar25d.test.mjs")], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "avatar checks passed" in r.stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_lip_sync_shapes_in_node():
    r = subprocess.run(["node", str(ROOT / "tests" / "js" / "voice-sync.test.mjs")], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "voice sync checks passed" in r.stdout


def test_rafika_hair_by_default_hijab_as_accessory():
    """She shows her hair unless the hijab accessory is chosen: every body and head has its hair layer."""
    cat = _read(AV / "catalog.js")
    assert 'headwear: "none"' in cat and '{ id: "hijab", label: "Hijab" }' in cat
    man = json.loads((ART / "female" / "manifest.json").read_text())
    heads = [p.stem[5:] for p in (ART / "female").glob("head_*.webp") if not p.stem.endswith("_hair")]
    for b in man["bodies"]:
        for f in (f"body_{b}_hair", f"mask_{b}_hair"):
            assert _webp_size(ART / "female" / f"{f}.webp") == tuple(man["size"]), f
    for n in heads:
        assert _webp_size(ART / "female" / f"head_{n}_hair.webp") == tuple(man["size"]), n
    assert 'look.headwear !== "hijab"' in _read(AV / "index.js")
    assert "HEADWEAR" in _read(AV / "studio.js") and "headwear" in _read(AV / "prefs.js")
