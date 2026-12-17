---
name: talk-motion-menu
description: Human-in-the-loop animation design for cinematic-talk-kit talks - Claude proposes Clean / Cinematic / Showstopper options for every scene (from research and the effects library), the speaker picks, and the picks are built and previewed. Use while storyboarding and whenever a talk feels plain.
---

# Motion menu: Claude proposes, the speaker picks

The speaker should never have to think up animations. For every scene you propose options, recommend one, and let them
choose with a click. Talks start animated, not plain. Kit: https://github.com/khushthakkar007/cinematic-talk-kit

Inputs: the storyboard (`talk-guided-builder` Stage 2), `talk/REFERENCES.md` from `talk-idea-scout` (if research ran), and the
**intensity** the speaker chose. The effects themselves are documented in `talk-show-engine` (Effects library).

## 1. Intensity dial (ask once, in Stage 1)

| Dial | Default pick per scene | Sound |
|---|---|---|
| **Calm** (boardroom, sensitive topics) | Clean everywhere; one Cinematic at the turn of the talk | off (`"sfx": false`) |
| **Cinematic** (default) | Cinematic for the hook, the turn, big numbers and the close; Clean elsewhere | on, `sfx_volume` 0.4–0.5 |
| **Blockbuster** (showcase, launch, competition) | Cinematic everywhere; Showstopper for 1–3 key moments | on |

The dial sets the recommendations. The speaker only changes the exceptions.

## 2. Three options per scene

| Tier | What it is | Cost |
|---|---|---|
| **Clean** | The pattern's own entrances, maybe one quiet effect (glow, halo) | none |
| **Cinematic** | 1–3 library effects timed to the spoken words, plus a sound. Written as `fx` in talk.json, no code | minutes |
| **Showstopper** | A bespoke custom scene (`talk-scene-builder`): 3D, particles, a choreographed diagram | 1–3 hours each, more risk |

Each option is **one line saying what the audience sees**, tied to the words it lands on, plus "inspired by" (a REFERENCES link)
when there is one. Mark one ★ recommended per scene, from the dial and the moment type.

## 3. Idea bank (moment type → effects)

| Moment | Cinematic recipe (fx) | Showstopper ideas |
|---|---|---|
| hook / title | `sweep` on the title, `trail` (sparks, dots, a shape that fits the subject) | particles assemble into the title or the speaker's own image |
| problem / threat | `vignette` (with a cold `tint`) + `creep` on the photo, `tremble` on the scary word, rumble | the threat looms in 3D, room lights dim |
| impact / energy / loud | `shockwave` from the object on each beat (thump) | the screen itself shakes; sound-wave visualiser |
| missing / question | `callout` with `label: "?"` on the gap (blip) | the missing piece is outlined and searched for |
| memory / first impression | `viewfinder` + shutter `flash` on the key words | a photo develops, polaroid-style |
| contrast / myth / X not Y | write `~~X~~` in the text, `strike` it, `glow` on Y | the wrong idea shatters, the right one assembles |
| the turn / the idea | step `palette` warms (or cools) the whole show, `halo` + `heartbeat` on the key words, chime | the backdrop transforms with the idea |
| journey / process | `trail` across the scene (footprints for walking or animals, chevrons for steps) | a pipeline where data flows node to node |
| number / result | `stat` + `glow` pulse + `halo` | bars or particles race to the number |
| object / prototype photo | `kenburns`, `callout`s naming its parts one beat at a time | a 3D turntable or exploded view (own models only) |
| close / thanks | `halo` pulses, `heartbeat` on "questions", warm `palette` | the talk's motif returns and settles |

Pick effects that **point at the idea**. An effect that doesn't make the meaning clearer is noise.

## 4. Present the menu, then let them pick

Per act, a compact table: `Scene · Clean · Cinematic · Showstopper` (★ on the recommendation), one line each.
Then use multiple-choice questions (up to 4 questions per call, so one call per act):
- First question of the first call: **"Use all my recommendations?"** (Yes / Let me choose per scene). Yes = done.
- Per scene: options Cinematic ★ / Clean / Showstopper (descriptions = the one-liners). They can type a change in their own words.
- Unattended (scheduled, or no answer): apply the recommendations and say so at the top of your next message.
Record the picks in `talk/BUILD_NOTES.md` (scene · pick · effects · notes) so later sessions don't re-ask.

## 5. Build the picks

- **Clean / Cinematic:** write the step's `fx` list, `palette` and text marks (`**hl**`, `~~strike~~`) in talk.json. Time each effect
  to the spoken words: `at` = seconds after the scene starts (words arrive ~0.07 s apart, so word n lands near 0.1 + 0.07·n),
  and `part` = which reveal beat (0-based) for one-by-one scenes. `python tools/check_talk.py` validates names and parts.
- **Showstopper:** queue it for `talk-scene-builder`; build Cinematic first as a fallback, so the talk is never blocked.
- Then capture frames (`node tools/capture.cjs --review review/`). Note: capture seeks timelines, so sounds and palette changes
  (which fire as the timeline plays) only show in a live run. Check those by stepping through with the show open.

## 6. Preview and react

When you can publish web pages (e.g. a Claude artifact), build a preview of the act and share it:
`python tools/make_preview.py --steps 1-6` → `preview/` (CDN libraries, only the media it uses; prints the file list).
Publish `preview/index.html` with the other files alongside. Space / arrows / click move through it; voice cues need the local server.
Ask for reactions in plain words and translate them:

| They say | You change |
|---|---|
| "too much" / "calmer" | drop to Clean on that scene, or remove one effect |
| "less shake" | `tremble` amount 0.15, count 6 |
| "quieter" / "no sounds" | `sfx_volume` 0.25 / `"sfx": false` (or `"sound": false` on one effect) |
| "slower" / "it's early" | raise `at`, or move it to the next `part` |
| "more wow here" | offer that scene's Showstopper |

## 7. Grow the library

When a custom effect proves reusable, promote it into `FX` in `show/index.html`: generic (no talk content), reversible (all on the
timeline, `both()` for side effects), sizes in cqw/cqh, accent colours via `var(--a1)`/`var(--a2)`, a one-line comment listing its
options in the same style as the others, and a default sound. Add it to the table in `talk-show-engine` and to the idea bank here.

## Rules

- No more than 3 effects on one beat, and at most one `flash` per scene (never strobing: photosensitive viewers).
- Sound is punctuation: short, quiet, on the beat. Never under the speaker's sentence for long.
- The speaker has the final say on taste. Recommend, don't push.
