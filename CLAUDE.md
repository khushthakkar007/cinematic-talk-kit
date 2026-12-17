# CLAUDE.md

This repo is the **cinematic-talk-kit**: it turns a PowerPoint into a cinematic, voice-cued live talk.

- To build a talk with someone, start with the **talk-guided-builder** skill in `.claude/skills/` and follow its stages.
- Claude proposes, the speaker picks: research with **talk-idea-scout**, then offer Clean / Cinematic / Showstopper options per
  scene with **talk-motion-menu** (effects library and sounds documented in **talk-show-engine**). Talks start animated, not plain.
- Bespoke animated/3D moments: **talk-scene-builder**, with the bundled `threejs-*` and `gsap-*` skills (MIT, see the LICENSE files).
- Content lives in `talk/talk.json` (+ `talk/media`). The engine is `show/index.html`; the presenter view is `show/presenter.html`.
- After any change: `python tools/check_talk.py`, then review frames with `node tools/capture.cjs --review review/` (server running:
  `python native/server.py --engine none --open none`). Look at the frames before showing anyone.
- Never invent facts, quotes or headlines; no copyrighted characters; logos only from the speaker's own files; ask before paid generations.
- Keep `talk/BUILD_NOTES.md` up to date (decisions, cue changes per rehearsal, what's left).
