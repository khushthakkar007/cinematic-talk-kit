---
name: talk-design
description: Design rules for cinematic, voice-cued talks built with the cinematic-talk-kit - the look, motion, typography, one-idea scenes, and how each kind of PowerPoint slide maps to a scene pattern. Use when storyboarding or styling a talk.
---

# Talk design: the look and the slide → scene mapping

A cinematic talk is not slides with animations. It is **one idea per scene**, appearing *as the speaker says it*, on a calm
dark stage where colour and motion point at the thing that matters. The audience reads less and listens more.

## The look (kit default: "dark cinematic")

- **Stage:** near-black (#04050a) with a slow particle field; a soft two-colour glow. Never pure black, never white slides.
- **Accent pair per act:** each act has its own two colours (`theme.palettes` in talk.json); the particles, glow, highlights and
  rules shift when the act changes, with a short "warp". Defaults: cyan/violet → mint/blue → amber/pink → violet/cyan.
  Brand talks: set the palettes to brand colours; keep contrast ≥ 4.5:1 for any text.
- **Type:** one display face (tight, -2% tracking, 650 weight) and one text face. Sizes are in `cqw` (fraction of stage width):
  titles 6–7.5, statements 3.2–5.6 (auto-shrinks with length), body 1.7–2.3, eyebrows 1.15 uppercase +22% tracking.
  Nothing on screen below ~1.3cqw — it won't read from the back of the room.
- **Highlight, don't bold:** wrap the 1–3 words that carry the idea in `**double stars**` → gradient text. One highlight per scene.
- **Space:** 7% padding on all sides; text blocks max ~70% width; left-align lists, centre titles/statements/stats.
- **HUD:** tiny act progress + "next cue" in the corners (H hides it; `"hud": false` turns it off for the real show if they prefer).

## Motion rules

- Elements **rise** in (3% of height, 0.9 s, power3.out), words of titles/statements arrive word by word (45 ms apart).
- Scenes change with a **0.6 s fade/scale-out → 0.9 s fade/scale-in**; never slide whole scenes sideways.
- Every step must **reverse cleanly** (Back plays it backwards). Side effects (video, sound) go through `both()`.
- If the speaker moves on mid-animation, the old step **finishes quickly** rather than snapping (the engine handles it).
- Prefer one reveal per spoken beat: `reveal: "one-by-one"` for lists/timelines/bars when each item gets its own sentence.
- Respect restraint: no spinning, typewriter text or repeated flashing. Big moments get *more time*, not more effects.
- **Effects** (the `fx` library: glow, halo, vignette, shockwave, viewfinder, strike, trail…) land **on the spoken word** they
  illustrate and point at the idea. At most 3 per beat; at most one `flash` per scene (photosensitivity). How much motion overall
  is set by the intensity dial (Calm / Cinematic / Blockbuster) in `talk-motion-menu`.
- **Colour tells the story:** the accent pair changes per act, and a single step can shift it (`palette`), e.g. cold and blue while
  describing a problem, warm the moment the idea arrives.
- **Sound is punctuation:** short synthesised effects (`sfx`) on beats, quiet (`sfx_volume` ≈ 0.4–0.5), never a bed under speech.
  Off for Calm talks or if the room's audio is unreliable.

## Slide → scene mapping

| On the slide | Scene pattern | Notes |
|---|---|---|
| Title slide | `title` | Title, optional eyebrow (speaker/date) and subtitle |
| Section header | `act` | "Act N" + name; the palette changes here |
| One big sentence / claim | `statement` | ≤ 160 characters; highlight the key words |
| Bullets (3–6) | `bullets` | `reveal: "one-by-one"` if they speak to each; sub-bullets become `detail` |
| Bullets (7+) | split into 2 scenes, or `compare`, or cut | Ask which points they actually say |
| Two columns / pros-cons / before-after | `compare` | Left and right titles + items |
| Photo full-bleed | `image` | Slow push; optional title + caption on a shade |
| Photo + text | `split` | Photo side left/right, up to 5 short points |
| One number | `stat` | Counts up; label says what it means; source in `note` |
| Bar/column chart | `bars` | Real values from the chart; highlight the one they talk about; `source` |
| Timeline / roadmap | `timeline` | Up to ~6 events; often one-by-one |
| Quote | `quote` | Exact words and attribution only — never invent |
| Logos / tools | `logos` | Only logo files the speaker supplies |
| Video clip | `video` | Moves on by itself when it ends (unless `loop`) |
| AI guest speaks | `character` | Full screen or `layout: "corner"`; subtitles on |
| Thank you / Q&A / handover | `end` | `tag` for "Over to Alex" (the co-presenter), `ask` for "Any questions?" |
| Diagrams, process flows, anything bespoke | custom scene (`talk-show-engine`) | Only when the moment matters |

Tables and dense charts: pull out the one row/number they talk about; offer the full table as a handout instead.

## Storyboard rules

- **One idea per scene.** If a slide makes two points, it becomes two scenes (the cue between them is the speaker's segue).
- **Words on screen ≠ words spoken.** Screen gets the noun phrase; the speaker says the sentence.
- **Acts:** 3–4 acts for a 15–20 minute talk (e.g. hook → how it works → what it means → what to do). Open with a question or
  a striking image, not an agenda. Close with one memorable line and a clean handover.
- **Pace:** ~130–140 spoken words a minute; a scene with 30+ seconds of talk needs something to change on screen (a reveal,
  a second beat) or it goes stale.
- **Characters** (AI guests) work best as *punctuation*: a question at the turn of an act, a reaction, a handover. Keep each
  line under ~25 seconds and give the speaker something to answer.

## Accessibility and the room

Test the frame sheet at 50% size: if it doesn't read, it won't read on a projector. Avoid red/green as the only distinction.
Subtitles on for characters. Projectors wash out dark greys: keep important text near-white and accents saturated.
