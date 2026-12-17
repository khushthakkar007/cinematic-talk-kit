---
name: talk-show-engine
description: How to build and change a talk in the cinematic-talk-kit - talk.json fields, every scene pattern, reveals, characters, music, custom scenes, the show-presenter link, and engine pitfalls. Use when writing or editing talk.json, show/index.html or talk/scenes.
---

# The show engine

`show/index.html` reads `talk/talk.json` and turns each step into a GSAP timeline: entering a step plays it forward, Back plays
it in reverse. The presenter view (`show/presenter.html`) is a second window linked through the local server.
**Edit talk.json for content; only touch index.html for engine changes.** Always run `python tools/check_talk.py` after editing.
Kit: https://github.com/khushthakkar007/cinematic-talk-kit

## talk.json

```jsonc
{
  "title": "…", "subtitle": "…", "speaker": "…", "target_minutes": 16,
  "acts": ["Opening", "How it works", "What it means"],      // step.act is 1-based into this
  "vocabulary": ["names", "jargon"],                         // helps speech to text spell them (NOT the cue phrases)
  "music": { "src": "media/music/bed.mp3", "volume": 0.1 },   // loops; ducks out under any clip with sound; "" = none
  "hud": true, "subtitles": true,
  "sfx": true, "sfx_volume": 0.5,                            // synthesised sound effects used by fx (false = silent)
  "theme": { "palettes": [["#6fd8ff","#a58bff"], …], "display_font": "…", "body_font": "…" },
  "characters": { "guide": { "name": "The Guide", "clips": { "intro": { "src": "media/characters/guide/intro.mp4", "line": "subtitle text" } } } },
  "custom_scenes": ["scenes/my-diagram.js"],
  "steps": [ { "name": "Unique name", "act": 1, "pattern": "statement", "text": "…", "cue": "phrase one|phrase two", "notes": "presenter notes",
               "fx": [{ "name": "glow", "at": 1.2 }],          // optional: effects from the library, on any pattern (see below)
               "palette": ["#ffb36b", "#ff7aa8"] } ]           // optional: this step's accent pair (fades in, and back on Back)
}
```
Media paths are relative to `talk/`. **Step names must be unique and stable**: presenter notes and thumbnails are keyed by name
(renaming a step orphans its notes). A step's **cue moves the show to the next step**. `**double stars**` = gradient highlight;
`~~double tildes~~` = words that can be struck out (fx `strike`).

## Patterns and their fields

| pattern | fields |
|---|---|
| `title` | title, subtitle, eyebrow |
| `act` | title (defaults to the act name), subtitle — set `act` to the new act number |
| `statement` | text, eyebrow, subtitle |
| `quote` | text, who |
| `bullets` | title, eyebrow, items (strings or {text, detail}), reveal, cues |
| `compare` | title, left {title, items}, right {title, items} |
| `logos` | title, logos [{src, label}] |
| `image` | src, title, caption, fit ("cover" or "contain"), alt |
| `split` | src, side ("left"/"right"), eyebrow, title, text or items |
| `stat` | value ("4.2", "12,288"), prefix, suffix, label, eyebrow, note, from |
| `bars` | title, bars [{label, value, display, highlight}], unit, source, reveal, cues |
| `timeline` | title, events [{year, label}], reveal, cues |
| `video` | src, title, muted, loop, auto_next (default true) |
| `character` | who, clip, layout ("full"/"corner"), auto_next (default true) |
| `end` | title, subtitle, eyebrow, tag ("Over to Alex"), ask ("Any **questions**?") |

**Reveals:** `"reveal": "one-by-one"` on bullets/timeline/bars expands into one step per item (named "Name · 2", "Name · 3").
`cues[k]` moves from item k+1 to item k+2; the step's own `cue` moves on after the last item. Custom scenes with `items` and
`"reveal": "one-by-one"` expand the same way (their `part(tl, t, k)` runs on each beat).

## Effects library (`fx`)

Reusable, reversible cinematic touches you add to **any** step in talk.json, no code. `talk-motion-menu` decides which to use.
```jsonc
"fx": [ { "name": "viewfinder", "target": "h2", "at": 1.0 },               // at = seconds after the scene starts entering
        { "name": "shockwave", "target": ".pic", "part": 1, "sound": false } ]  // part = reveal beat (0-based) for one-by-one steps
```
Common options: `target` (CSS selector inside the scene), `at`, `part`, `sound` (false, or another sound name), `color`.
Sounds (`kit.sfx`): tap, shutter, whoosh, rumble, thump, blip, chime — synthesised, no files, silent in capture mode.

| fx | What the audience sees | Options (defaults) | Sound |
|---|---|---|---|
| `trail` | marks walk across the scene and fade | shape paw/dot/star/chevron/spark or SVG, count 11, y 86 (cqh), from 5, to 95 (cqw), size 4.4, every 0.3, zigzag, stay, opacity | tap each |
| `viewfinder` | camera brackets snap round the target, then a shutter flash | target h2, gap 3, flash true, flashAt 0.8 | shutter |
| `flash` | one full-screen flash | strength 0.8, color | shutter |
| `vignette` | the room darkens from the edges (optional cold tint); stays under captions | strength 0.92, x/y 50 (%), tint, duration 1.4, to 1, over false, above | — |
| `tremble` | the target shakes briefly | target img, amount 0.3 (cqw), count 10 | rumble |
| `creep` | the target looms slowly closer | target img, scale 1.07, duration 1.8 | — |
| `kenburns` | slow push-in on a picture | target img, scale 1.08, duration 6 | — |
| `shockwave` | rings ripple out from the target, which punches per wave | target img, waves 2, rings 3, gap 0.38, size 70 (%), y 50 | thump per wave |
| `callout` | a dashed ring (optional label) blinks over a spot on a picture | target img, x/y/d (% of the picture box), label, blink 3, style dashed | blip |
| `strike` | `~~words~~` get a line through and fade | target .strike, fade 0.3 (false = keep) | — |
| `glow` | the target glows in the accent colour | target .hl, size 1.3, pulses 0 (= stays lit) | — |
| `halo` | a soft accent light blooms behind the content | x 50, y 52, size 70 (cqw), opacity 1, pulses 0 | — |
| `heartbeat` | the target beats like a heart | target .hl, beats 2, scale 1.06 | chime |
| `pop` | the targets bounce in | target .w (words), stagger 0.06 | — |
| `sweep` | a beam of light sweeps across the target | target h2, color, duration 1.1 | whoosh |
| `sound` | just a sound on this moment | sound whoosh | (the one named) |

Useful targets: `h1`/`h2` (headline), `.w` (each word), `.hl` (highlighted words), `.strike`, `.pic` (split photo), `.media`
(image/video pattern), `.val` (stat number), `.ask .hl` (end slide). `check_talk.py` rejects unknown effect or sound names and
out-of-range parts. Capture mode seeks timelines, so sounds and palette changes only show in a live run.

**Characters:** a `character` step plays the clip with subtitles, ducks the music, pauses voice cues (the presenter ignores the
room while a character speaks) and, when the clip ends, moves on by itself. Chain clips with no speaker line between them as
consecutive character steps (each auto-advances) — that is how "two clips back to back" works. `layout: "corner"` plays over
the current scene. Clip-to-clip changes crossfade directly (no dark gap between clips).

## Custom scenes

For anything ambitious (3D, particles, choreographed diagrams) follow `talk-scene-builder`; this is just the contract.

`talk/scenes/name.js` (listed in `custom_scenes`; see `talk/scenes/example-orbit.js`):
```js
registerScene("my-diagram", (step, kit) => {          // kit = { gsap, THREE, media, rich, words, rise, both, esc, sfx, fx, go }
  const el = document.createElement("section"); el.className = "scene"; el.innerHTML = `<h2 class="display">${kit.rich(step.title)}</h2>…`;
  return { el,
    enter(tl, t, part, i) { kit.rise(tl, el.querySelectorAll("h2, .node"), t, 0.1); },   // add tweens at time t on the step's timeline
    part(tl, t, k) {},                                                                      // optional: extra beats if you expand steps yourself
    leave(tl, t) {} };                                                                      // optional: stop media etc.
});
```
Then `"pattern": "my-diagram"` on a step. Inside a scene, library effects work too: `kit.fx.shockwave(tl, t, el, { target: ".pic" })`,
and sounds: `kit.both(tl, t, kit.sfx.whoosh, null)`. Use `cqw/cqh` units, `.display`, `.eyebrow`, `.hl`, and `var(--a1)/var(--a2)` so it follows
the act palette. Wrap rich text in a single element if the parent is a grid/flex (otherwise words become separate items). Use
`kit.both(tl, t, forward, backward)` for anything with side effects so Back undoes it. Three.js is available for 3D moments; keep
one renderer per scene, pause it when the scene is hidden. Libraries are vendored in `show/lib` (offline).

## How stepping works (don't break these)

- One paused timeline per step. `go(i)`: forward → the previous step finishes quickly (0.9 s) if mid-way, skipped steps jump to
  the end, then step i plays; backward → the current step reverses (×1.25), skipped ones jump to the start.
- A pending start is killed if the speaker moves again (no late-starting steps). Never add `setTimeout` side effects — use the timeline.
- Scenes are "base" (replace each other) or "overlay" (corner characters). Transitions are computed from base/overlay changes.
- Keys: Space/→/PageDown next, ←/PageUp back, F full screen, H HUD, R rehearsal panel. Mouse: left-click next, right/shift-click back. Touch: swipe.
- `?capture=1` = no sound/autoplay and `window.__show.seek(i, p)` for frame capture; `?talk=path.json` loads another talk file.

## The presenter link

Show → server `POST /state` (every change + 1.5 s heartbeat: cur, steps[name,cue,act], target, title, speaker, music, speaking, gpu).
Presenter → server `POST /cmd` {action: next|back|goto|music}; the show polls `/cmd`. BroadcastChannel `talk-show` is the backup and
carries the rehearsal panel messages (`reh`, `reh-status`). Both windows must be opened by setup (same browser profile).

## Pitfalls we hit (and the fixes)

- **Identity checks on polled data fail:** the presenter replaces its steps array on every poll; compare indexes, not objects.
- **A comment swallowing a line** (e.g. `// …` before a statement on the same line) silently broke the start screen once. Keep one statement per line in edits.
- **Elements with their own `opacity:0`** stay invisible when their parent fades in — `set` them in the timeline.
- **`fromTo` renders its start state when the timeline is built** (immediateRender), even for a later beat. If that start state is
  visible (a ring at opacity .75), it shows up early. Use `tl.set(...)` then `tl.to(...)` at the beat, or `immediateRender: false`.
- **Gradient text on per-word spans** must be on each word (handled in `words()`), or highlighted words vanish.
- **A browser blocks sound** until a click: the start screen click unlocks audio; setup opens the show with autoplay allowed.
- **Changing the file the presenting computer runs:** copies can silently fail — verify with `tools/check_copy.py`, then hard-refresh both windows.
