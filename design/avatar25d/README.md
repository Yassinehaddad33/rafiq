# Rafiq 2.5D character art: source sheets

These sheets are the source of every picture of Rafiq in the app. `scripts/build_avatar25d.py` turns
them into the layers in `app/static/avatar/art/` (run it again after changing a sheet).

## How they were made

Generated on 2026-11-30 with Figma's AI image generation (model `gemini-3.1-flash-image`, one
`gpt-image-2.5-sunburst` trial not used), from text prompts written for this project, following the
two reference images supplied by the project owner (Pixar-style rendered character, Tunisian chechia,
white jebba with gold embroidery, hijab variant). On 2026-12-01 the five male sheets were regenerated
bare-headed (short wavy dark hair, no chechia) at the owner's request, same model and prompts otherwise. No third-party character, artwork or asset was copied.
The working Figma file is "Rafiq avatar character sheets" in the owner's Figma drafts.

Every sheet is a regular grid of the same character with the same camera, so cells can be aligned:

| Sheet | Grid | Cells |
|---|---|---|
| `male_core.png` | 3×2 | smile, blink, "ah", "oh", "ee", listening |
| `male_expr_b.png` | 3×2 | thinking, laughing, concerned, surprised, encouraging (wink), happy |
| `male_outfits_a.png` | 3×2 | black hoodie, cream hoodie, green sweater, black suit, shirt and tie, navy sweater |
| `male_outfits_b.png` | 4×2 | sand / burgundy / teal jebba, lavender shirt, sky linen, beige linen, red shirt, olive polo |
| `male_gestures_a.png` | 4×2 | wave, thumbs up, celebrate, hand on heart; white jebba (top) and burgundy jebba (bottom) |
| `female_core.png` | 3×2 | as `male_core` (with hijab) |
| `female_expr_b.png` | 3×2 | as `male_expr_b` |
| `female_outfits_a.png` | 3×2 | cream hoodie, rose cardigan, sage sweater, navy blazer, black blouse, camel coat |
| `female_outfits_b.png` | 3×2 | burgundy kaftan, teal kaftan, white dress, sky tunic, yellow blouse, white tunic |

The prompts are recorded in the session that produced them; the essentials: "stylized 3D animated
character, Pixar-quality render, soft warm studio lighting … a friendly young Tunisian man in his late
20s … neatly trimmed full dark beard, deep red Tunisian chechia … white traditional Tunisian jebba …
vertical gold embroidered band … perfectly regular grid … exactly the same camera, pose, head size and
head position … plain warm cream background … only the face [or: clothes] changes".

## Licence and use

AI-generated images; their use is governed by the terms of the generation service (Figma AI). They are
original to this project and are used only inside the Rafiq app. Have a human review them before any
public or commercial release (likeness, cultural details, quality on real devices).

## Not yet drawn (credits ran out for the month)

Gesture poses for the other outfits and for the female character: those outfits act gestures out with
head expressions, motion and small effects instead. To add them, generate a 4×2 sheet like
`male_gestures_a.png`, add it to `SHEETS` in the build script, and list the poses in `catalog.js` (`gestures`).

## Rafika without the hijab (2026-12-04)

Rafika comes in two looks the person picks in the studio: without the hijab (default) and with it. The hijab
pictures above are kept unchanged. The no-hijab sources were made by the project owner in the Gemini app from
the hijab sheets (same grid, only the hijab replaced by hair): `sheets/female_core_hair.png`,
`sheets/female_expr_b_hair.png` and `mouths/grid_hair.png`. `scripts/build_rafika_hair.py` turns them into the
`*_hair` layers (faces, expressions, the 7 lip-sync mouths, and her hair on all 13 outfits, with a plain round
neckline in the outfit's colour where the hijab covered it). `hair/kontext_dress_cream.jpg` is an earlier
FLUX.1 Kontext [dev] trial, no longer used by the build.
