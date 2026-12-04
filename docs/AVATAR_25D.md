# Rafiq, the 2.5D companion

The patient app shows Rafiq as a rendered, Pixar-style character in the look of the two reference
images: a bearded man with short dark hair and a white jebba with gold embroidery, and a woman in a
hijab. (The man's red chechia was removed on 2026-12-01 at the owner's request: his sheets were
regenerated bare-headed.) He appears on the home screen, on the call screen and in the **My Rafik** editor. It
replaces both the original 2D photo face (kept only as a fallback) and the 3D versions tried before,
which were rejected.

## How it works (2.5D)

- **Pictures, not a 3D engine.** Every picture comes from generated character sheets
  (`design/avatar25d/`), turned into layers by `scripts/build_avatar25d.py`:
  - each cell is aligned to the character's reference cell by template matching on the top of the head;
  - **head layers** (12 per character: smile, blink, "ah", "oh", "ee", listening, thinking, laughing,
    concerned, surprised, encouraging, happy) have a transparent background and stop under the chin;
  - **body layers** are whole aligned cells (15 male outfits, 13 female outfits, 8 male gesture poses);
  - **masks** mark the clothes (red channel) and the hijab (green) for recolouring; a GrabCut silhouette
    keeps cream and white clothes apart from the cream backdrop.
- **At runtime** (`app/static/avatar/index.js`) a head layer sits on a body layer in the page. Because all
  heads come from aligned frames, swapping only the head gives blinking, lip-sync and expressions, and
  every outfit shows the same face. Breathing, head sway, nods, gestures and effects are CSS / Web
  Animations transforms. Colours are re-tinted on a canvas with the masks (shading kept).
- **Lip-sync**: same timing source as before (`voice-sync.js`, ElevenLabs per-letter timings or the browser
  voice's estimate); the mouth shape picks the "ah", "oh", "ee" or closed-smile head every frame.

## What the person can do

| Area | Behaviour |
|---|---|
| Characters | Male (beard, short hair) and female (hijab), same art style. Switching plays a shrink-and-pop and a wave. |
| Clothes | Traditional (jebbas, kaftans), Casual (hoodies, sweaters, cardigan), Formal (suit, shirt and tie, blazer), Summer (linen shirts, polo, tunics, blouse). Picture cards are the real layers stacked. |
| Accessories | Round / square glasses or sunglasses (both). |
| Colours | Outfit colour (12), hijab colour (8), skin tone (4). |
| Expressions | 10: smile, content, listening, surprised, thinking, encouraging, happy, concerned, laughing, speaking; tap to see one on Rafiq. |
| Actions | Wave, thumbs up, celebrate, thank you (drawn poses on the white and burgundy jebbas; motion and effects elsewhere), laugh, nod, clap, dance, think, surprise, encourage, goodbye. Tapping Rafiq makes him react. |
| Apply / Reset | Changes show at once on a draft; **Apply changes** saves (this device, per person, `rafik_avatar_v3:<patient id>`), **Reset** returns to the saved look; leaving with unsaved changes asks first. |
| Call | idle → smile and blinks; listening → listening face, head tilt; thinking → thinking face and 💭; speaking → lip-sync and small nods; greeting → wave; end of call → goodbye; safety message → concerned face, no playful gestures. |
| Voice | `/api/tts` and `/api/tts/stream` receive `companion` (`male` / `female`) and use that companion's ElevenLabs voice for the language (`ELEVENLABS_VOICE_RAFIK_*` / `ELEVENLABS_VOICE_RAFIKA_*`); a missing one falls back to the browser voice, never to the other companion's. |
| Accessibility | Text labels on everything, large targets, Derja translations, RTL, reduced motion (no sway, gestures only on request), loads nothing from the internet. |

## Files

```
app/static/avatar/
  catalog.js     characters, outfits by category, expressions, accessories, colours, actions
  prefs.js       load / save / sanitise the look (localStorage, per person)
  index.js       the 2.5D rig, recolouring, states, gestures, effects, lip-sync, portraits, window.RafikAvatar
  studio.js      the editor (Clothes, Accessories, Colors, Expressions, Actions; Reset / Apply changes)
  voice-sync.js  loudness and mouth shape of the playing voice (shared with the photo fallback)
  avatar.css     the rig, the effects and the editor
  art/<male|female>/  WebP layers + manifest.json (about 2.5 MB in all)
design/avatar25d/     source sheets and their provenance
scripts/build_avatar25d.py   sheets -> layers (needs numpy, Pillow, opencv-python; not used at runtime)
```

## Limitations

- Gesture poses are drawn only for the white and burgundy jebbas (male); other outfits and the female
  character act gestures out with expressions, motion and effects. Image-generation credits ran out for
  the month; see `design/avatar25d/README.md` to add more.
- "Views" (profile, back) from reference 2 are not included: the companion always faces the person.
- Recolouring keeps the shading but can leave a few pixels of the original colour at edges.
- The art is AI-generated (Figma AI); review it before public release. The Derja labels need a native speaker's read.
