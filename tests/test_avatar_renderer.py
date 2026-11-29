"""The 3D avatar ships its model, colour textures and licence, and avatar.mjs exports mount()."""

from pathlib import Path

VENDOR = Path("app/static/vendor")


def test_avatar_assets_and_entrypoint():
    src = (VENDOR / "avatar.mjs").read_text(encoding="utf-8")
    assert "export async function mount(" in src
    for f in ("rafik.fbx", "m013_head_color.png", "m013_body_color.png", "m013_opacity_color.png", "LICENSE"):
        assert (VENDOR / "rafik" / f).stat().st_size > 0, f
    assert "MIT License" in (VENDOR / "rafik" / "LICENSE").read_text()
    fbx = (VENDOR / "rafik" / "rafik.fbx").read_bytes()
    for morph in (b"AK_25_JawOpen", b"AU_45_Blink"):  # names avatar.mjs drives
        assert morph in fbx, morph
