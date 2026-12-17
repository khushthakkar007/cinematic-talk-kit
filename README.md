# Cinematic Talk Kit

Turn a PowerPoint into a **cinematic, voice-cued live talk**: a full-screen show that moves when you say your cue words, a
presenter view with notes, mic check and rehearsal coaching, optional AI guest characters, and tools to finish the recording.

Built with Claude. The skills in `.claude/skills/` guide Claude (and you) through the whole thing, step by step.

## Quick start

1. **Use this template** (or clone) into a folder named after your talk.
2. Ask Claude: *"Use the talk-guided-builder skill. Here's my deck."* and attach your `.pptx`. It will import it, ask you to
   pick a design route (faithful, reimagined or hybrid) and an intensity (calm, cinematic or blockbuster), research how others
   have staged moments like yours, then propose animation options for every scene. You pick (or take its recommendations),
   and it builds act by act, with a live preview you can watch before rehearsing.
3. On the computer you'll present from: double-click **setup.bat** (Windows) or run **./setup.sh** (Mac/Linux). It checks the
   machine, recommends how to do speech to text (NVIDIA GPU, processor, or cloud), installs it, and opens **two windows**:
   the show (drag it to the projector, press **F**) and the presenter view.
4. Presenter view → **System check** (mic, Boost, speech to text) → **Rehearse** a few times → **Present**.

Try it now: the repo ships with a demo talk (`talk/talk.json`) that uses every scene pattern and a range of effects.

## What's inside

| Path | What |
|---|---|
| `show/index.html` | The show: scene patterns, effects library (`fx`) and sound effects, act palettes, particle backdrop, characters, music, keyboard/mouse/clicker |
| `show/presenter.html` | Presenter view: now/next, the cue to say, notes, slide list, timer; System check; Rehearse (records + analyses) |
| `talk/talk.json` | Your talk: every scene, cue and note (see `.claude/skills/talk-show-engine`) |
| `native/` | Local server (show ↔ presenter link, notes, rehearsals, speech to text) and the setup scripts |
| `tools/pptx_to_talk.py` | PowerPoint → `talk.json` draft (text, bullets, notes, pictures, chart data) |
| `tools/check_talk.py` | Finds broken media, unknown patterns or effects, risky cues |
| `tools/make_preview.py` | A self-contained web preview of the talk (or one act) to share or publish |
| `tools/capture.cjs` | Frame-by-frame review and presenter thumbnails (Playwright) |
| `tools/analyse_rehearsals.py` | Timing vs target, "note to Claude" instructions, cue suggestions from what you actually said |
| `tools/check_copy.py` | Verifies the presenting computer really has the latest files |
| `tools/post/` | After the talk: clean the voice, trim the recording without re-encoding, make subtitles |
| `.claude/skills/` | talk-guided-builder · talk-idea-scout · talk-motion-menu · talk-design · talk-show-engine · talk-scene-builder · talk-voice-cues · talk-rehearse-test · talk-characters-post, plus 11 Three.js and 5 GSAP library skills (MIT) |

## Controls

Space / → / click = next · ← / right-click = back · F = full screen · H = hide the corner labels · R = rehearsal panel.

## Requirements

Chrome or Edge. Python 3.10–3.12 (setup can install it on Windows). Optional: an NVIDIA GPU (fastest offline speech to text),
an ElevenLabs key (cloud speech to text), an Anthropic key (AI cue judge), Node + Playwright (frame review), ffmpeg (post tools).

Libraries: three.js r186 (MIT) and GSAP 3.15 (free, standard GreenSock licence) are vendored in `show/lib` so the show runs offline.

## Licence

MIT (see `LICENSE`). The vendored libraries and bundled library skills keep their own licences (see `NOTICE.md`).

## Privacy

API keys you paste into the presenter view stay in that browser (localStorage) and are sent only to the service they belong to (the ElevenLabs key passes through your own local server on the way).
Rehearsal recordings, notes, the machine profile and downloaded models are git-ignored, so they never leave your computer by accident.
