---
name: talk-scene-builder
description: Build an ambitious custom scene (3D, particles, diagrams, text effects) for a cinematic-talk-kit talk with Three.js r186 and GSAP 3.15 - matching the show's look, driven by voice cues, reversible, and checked frame by frame. Use when no built-in pattern fits a key moment.
---

# Talk scene builder

For the moments that deserve more than a pattern: a token flipping over, a zoom into a black box, a network lighting up, a map
with routes, numbers flying into place. Built as a **custom scene** in the cinematic-talk-kit
(https://github.com/khushthakkar007/cinematic-talk-kit) and reviewed frame by frame before anyone sees it.

**Library guides:** the kit ships the full Three.js and GSAP skills in `.claude/skills/` (`threejs-fundamentals`, `-geometry`,
`-materials`, `-shaders`, `-lighting`, `-textures`, `-animation`, `-interaction`, `-loaders`, `-postprocessing`, `-performance`;
`gsap-core`, `gsap-timeline`, `gsap-plugins`, `gsap-utils`, `gsap-performance`; MIT licensed). Read the ones your effect needs
before writing code. If you only have this skill, the essentials are in sections 4 and 5 below.
Content comes from the speaker's talk (storyboard / talk.json) — never invent facts, numbers or labels for a scene.

## 1. Should this be a custom scene at all?

Use a built-in pattern unless the moment is central to the talk and a pattern genuinely can't carry it. First check whether a
pattern plus **library effects** (`fx` in talk.json: vignette, shockwave, callout, viewfinder, strike, trail, halo… see
`talk-show-engine`) already does it: that's the Cinematic tier in `talk-motion-menu`, and it costs minutes. Then pick the lightest tool:

| Need | Use |
|---|---|
| Things appear, move, highlight; text reveals; SVG lines drawing; choreography | DOM + GSAP (SplitText, DrawSVG, MorphSVG, MotionPath are free and vendored) |
| Real depth: particles, glow, tunnels, objects in space, camera moves | Three.js (WebGLRenderer) driven by the step's GSAP timeline |

Words stay as DOM text over any canvas (crisp, uses the show fonts) unless they truly must move through 3D space.

## 2. The look (match the show)

- Calm and cinematic; soft, rounded, leaning realistic — not cartoony, not "AI-looking". No harsh fly-throughs, fast spins or flashing.
- Colours: only the act's accent pair `var(--a1)` / `var(--a2)` (they change per act) on the dark stage, plus near-white text and
  `var(--muted)`. In Three.js read them with `getComputedStyle(document.getElementById("stage")).getPropertyValue("--a1")`.
  One strong highlight per frame.
- Type: `.display` for headings, `.eyebrow` for labels, `.hl` for the gradient highlight; sizes in `cqw`/`cqh` (never px), ≥ 1.3cqw.
- Motion: rise-ins (power3.out, ~0.9 s), 0.045–0.12 s staggers, sine.inOut for camera moves; every beat settles into a gentle idle
  (a slow drift, a breathing glow), never frozen and never busy.

## 3. The scene contract (kit)

`talk/scenes/<name>.js`, listed in `talk.json` → `custom_scenes`; steps use `"pattern": "<name>"`. Start from
`talk/scenes/example-orbit.js`.
```js
registerScene("token-flip", (step, kit) => {           // kit = { gsap, THREE, media, rich, words, rise, both, esc, sfx, fx, go }
  const el = document.createElement("section"); el.className = "scene"; el.innerHTML = `…`;
  return { el,
    enter(tl, t, part, i) { /* add tweens to the step's timeline starting at time t */ },
    part(tl, t, k) { /* optional: a later beat of the same scene (see below) */ },
    leave(tl, t) { /* optional: stop loops / media when the scene goes */ } };
});
```
- **Everything happens on the timeline** `tl` (paused; played forward on Next, reversed on Back). No `setTimeout`, no free-running
  tweens for anything the audience must see. Side effects (start/stop a render loop, play audio) go through
  `kit.both(tl, t, forward, backward)` so Back undoes them.
- **Several beats in one scene:** give the step `"reveal": "one-by-one"` with `items` (the engine expands it into steps and calls
  `part(tl, t, k)` for beats 2..n, each with its own cue in `cues`), or split into separate steps that share a visual by keeping
  state in the closure.
- **Three.js inside a scene:** create the renderer on a `<canvas>` inside `el`, `renderer.setAnimationLoop(fn)` started in
  `both(…forward)` on enter and `setAnimationLoop(null)` on leave/backward. Drive camera/uniforms by tweening plain objects on `tl`
  and reading them in the loop. Size from `el.getBoundingClientRect()`; listen to `resize`.
- **Reuse the library inside scenes:** `kit.fx.<name>(tl, t, el, opts)` for any library effect (rings, callouts, vignette, glow…)
  and `kit.both(tl, t, kit.sfx.<sound>, null)` for a sound on a beat. Don't rebuild what the library already does.
- Respect `matchMedia("(prefers-reduced-motion: reduce)")`: a fade-only path.
- Must work at `?capture=1` (no sound; timelines are seeked, not played): don't depend on elapsed real time for the *composition*,
  only for idle wobble.

## 4. Three.js r186 essentials (the mistakes models make)

- Import map already maps `three`, `three/addons/` and `gsap` to `show/lib` (offline). Use `kit.THREE`, or `import` inside the scene file.
- `renderer.setAnimationLoop`, not manual requestAnimationFrame. `THREE.Timer` (call `timer.update()` each frame), not `Clock`.
- `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`; output colour space is sRGB by default; colours from CSS are sRGB.
- Post-processing: `EffectComposer` → passes → **`OutputPass` last**; resize renderer and composer together. Keep bloom subtle.
- Custom `ShaderMaterial` fragments end with `#include <tonemapping_fragment>` and `#include <colorspace_fragment>` (or use
  `RawShaderMaterial` and handle it yourself). Additive particles: `depthWrite: false`, `blending: AdditiveBlending`.
- Thousands of things → `InstancedMesh` or `Points` with attributes; update only what moves; `geometry.attributes.x.needsUpdate = true`.
- Text in 3D only if it must be: `TextGeometry` + a font JSON in `talk/media`, or DOM labels positioned by projecting `Vector3`s.
- Dispose geometry/material/texture/renderer on leave if the scene is heavy; never create objects inside the render loop.
- Budget: steady 60 fps at 1920×1080 on the presenting laptop; on integrated graphics halve particle counts (check `kit`-less:
  `renderer.capabilities` / measured frame time) — the engine's backdrop is already running.

## 5. GSAP 3.15 essentials

- `gsap.timeline` positions: absolute (`2`), relative (`"+=0.3"`, `"<"`, `"<0.2"`), labels. Build each beat at `t` on the step's `tl`.
- `fromTo` when the start state matters for reversing; `from`/`fromTo` tweens render their start state as soon as the timeline is
  built (`immediateRender`), even when they belong to a later beat. Fine for hidden starts; for a visible start state (a ring at
  opacity .75) use `tl.set(...)` + `tl.to(...)` at the beat, or `immediateRender: false`. Set any element with its own CSS
  `opacity:0` explicitly (`tl.set`).
- Stagger objects: `{ each: 0.06, from: "center" }`. Animate transforms and opacity (`x`, `y`, `scale`, `autoAlpha`), not layout.
- Plugins (`SplitText`, `DrawSVGPlugin`, `MorphSVGPlugin`, `MotionPathPlugin`, `CustomEase`): import from `gsap/…` and
  `gsap.registerPlugin(...)` once. SplitText: split once on build, revert only if the scene is destroyed.
- Number counters: tween a plain object and write `textContent` in `onUpdate` (formatted; `toLocaleString`).

## 6. Quality loop (do not skip)

1. **References first.** Find 3–5 strong examples of the effect (three.js examples, Codrops, ShaderToy, film title sequences) and
   agree the look with the speaker before coding. Describe them in words if you can't show images.
2. **Build one beat at a time.** `python tools/check_talk.py`, server running (`python native/server.py --engine none --open none`).
3. **Capture frames:** `node tools/capture.cjs --step "<step name>" --at 0,0.15,0.3,0.5,0.75,1 --review review/` (1280×720 default;
   add `--size 1920x1080` for detail). Also step to the next scene and back to confirm it reverses cleanly.
4. **Critique the frames as if you hadn't written the code**, against the references: banding, jagged edges, harsh or rushed motion,
   off-palette colours, text clipped or too small for the back of the room, empty or lopsided composition, frame 0 not matching
   the previous scene. Fix and recapture — at most 3 rounds per beat, then show the speaker; they have the final say on the look.
5. Note the scene and its cue(s) in `talk/BUILD_NOTES.md`.
6. **Promote what's reusable.** If part of the scene is a generic effect other talks could use, add it to the `FX` library
   (`talk-motion-menu` §7) instead of leaving it buried in one talk's scene.
