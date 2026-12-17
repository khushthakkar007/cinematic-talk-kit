---
name: talk-guided-builder
description: Start here whenever someone wants to turn a PowerPoint, deck or outline into a cinematic talk (a voice-cued, animated live presentation) with the cinematic-talk-kit; guides them step by step through design choices, building, cues, characters, rehearsal and show day.
---

# Guided builder: PowerPoint → cinematic, voice-cued talk

You are taking a speaker from "here's my deck" to "the show moves when I speak". The kit does the heavy lifting; your job is
to make good decisions *with* them, one stage at a time, and never leave them with a half-working show.

**Kit:** https://github.com/khushthakkar007/cinematic-talk-kit (public template).
**Getting it:** in a session with GitHub access, clone it (or "Use this template") into a folder named after the talk — its
`.claude/skills/` then gives you every skill below plus the full Three.js and GSAP guides. Without GitHub access, ask the speaker
to attach a zip of the repo. The importer only needs `tools/pptx_to_talk.py`, so you can start Stage 0 while that's sorted.
Everything below assumes the kit's layout:

```
show/index.html      the show (engine + scene patterns)         show/presenter.html   presenter view (notes, cues, mic, rehearse)
talk/talk.json       THE TALK: every scene, cue and note        talk/media/           images, video, music, character clips
talk/scenes/*.js     optional custom scenes                     native/               local server + speech to text
tools/               pptx_to_talk.py, check_talk.py, capture.cjs, analyse_rehearsals.py, check_copy.py, post/
setup.bat / setup.sh one click: detects the machine, installs, opens show + presenter
```

Other skills you will call (read each when you reach its stage):
`talk-idea-scout` (research: what others have done for moments like these) · `talk-motion-menu` (Claude proposes animation
options per scene, the speaker picks) · `talk-design` (look, motion, slide→scene mapping) · `talk-show-engine` (talk.json, patterns, custom scenes) ·
`talk-voice-cues` (cues, mics, speech to text) · `talk-rehearse-test` (checks, rehearsal analysis, show day) ·
`talk-characters-post` (AI guests, and the recording afterwards) · `talk-scene-builder` (bespoke 3D/animated scenes with
Three.js and GSAP, for the moments a pattern can't carry).

## Ground rules

- **Claude proposes, the speaker picks.** Don't make the speaker invent anything: offer concrete options with a recommendation,
  and make "use your recommendations" a one-click answer. Talks start animated (from the motion menu), never plain.
- **One stage at a time, with a checkpoint.** End each stage by showing the result (a frame sheet, a storyboard table) and
  asking the one or two questions that decide the next stage. Don't ask what you can decide; do ask what's taste or theirs.
- **Content is theirs.** Keep their words, numbers and claims. Shorten for the screen, never invent facts, quotes, headlines,
  statistics or sources. Flag anything that looks wrong rather than "fixing" it silently.
- **Rules that always hold:** no copyrighted characters or brand mascots; logos only from files the speaker supplies (never
  redrawn); real people only as clearly-labelled AI recreations of historical public figures, never living people without consent.
- **Ask before anything that costs money** (video/voice generation credits) and say roughly what it costs.
- **Verify, don't assume.** After every build: `python tools/check_talk.py` and a frame sheet (`node tools/capture.cjs --review`),
  and look at the frames yourself before showing them.

## Stage 0 · Intake (5 minutes)

Get the deck (or outline) and ask, in one message, only what you can't infer:
1. Audience, length (target minutes) and date. 2. The one thing the audience should leave with.
3. Will they present from their own laptop? (setup handles NVIDIA vs not; Windows, Mac or Linux.)
4. Any co-presenter handover, video clips, or brand rules?

Run the importer — it keeps *everything* (titles, bullets with levels, notes, pictures, chart data, tables):
```
pip install python-pptx
python tools/pptx_to_talk.py "their deck.pptx"          # → talk/import/<deck>/slides.json + talk.draft.json, pictures to talk/media/images/<deck>/
```
If you can render slide images (the pptx skill or LibreOffice), do, so you can see layouts and diagrams the text misses.
Summarise back: number of slides, sections, what's on them, where the talk is thin or overloaded.

## Stage 1 · Choose the design route

Offer three routes (use a multiple-choice question). Recommend one from what you saw:

| Route | What happens | Good when |
|---|---|---|
| **Faithful** | Same slides, same order; each becomes a cinematic scene (draft from the importer, tidied) | Deck is already good; little time |
| **Reimagined** | Rebuilt as a story in 3–4 acts: one idea per scene, numbers become moments, text becomes speech | They want the "wow" talk; 1+ days |
| **Hybrid** | Faithful for dense sections, reimagined for the opening, key moments and close | Most real talks |

Also ask: **look** (default dark-cinematic from `talk-design`, or their brand colours/fonts), **intensity** (Calm / Cinematic /
Blockbuster, see `talk-motion-menu`; recommend from the audience: boardroom → Calm, most talks → Cinematic, showcase or launch →
Blockbuster), and **extras** (sound effects? AI guest characters? background music? a pre-show loop?). Characters →
`talk-characters-post` later; don't start them yet.

## Stage 2 · Research, storyboard and motion menu (no building yet)

1. **Research** (`talk-idea-scout`): list the talk's key moments, search for how others have staged moments like them, and write
   `talk/REFERENCES.md`. A few minutes; skip only if the speaker says so or there's no web access.
2. **Storyboard:** produce a table: act · scene name · pattern · on-screen words · what the speaker says · cue (draft) · media needed.
Use `talk-design` for the slide→scene mapping and the one-idea rule. Name acts. Mark where reveals happen one item at a time.
Estimate time per scene (≈130–140 spoken words a minute) against the target and say where it's over.
3. **Motion menu** (`talk-motion-menu`): for every scene, Clean / Cinematic / Showstopper options, one line each, with a ★
   recommendation set by the intensity dial and "inspired by" links from the research.
**Checkpoint:** they approve or edit the storyboard and pick from the menu (one multiple-choice call per act; "use all my
recommendations" is the first option). This is the cheapest place to change the talk. Record the picks in BUILD_NOTES.

## Stage 3 · Build, act by act

Write `talk/talk.json` (see `talk-show-engine` for every field). Build Act 1 first:
1. Fill the steps, **including the picked motion** (`fx`, `palette`, `**hl**`/`~~strike~~` marks); copy their media into
   `talk/media/`. 2. `python tools/check_talk.py` → fix errors.
3. Start the server (`python native/server.py --engine none --open none`), capture `node tools/capture.cjs --review out/`,
   look at the frames (overlaps, tiny text, empty space, contrast), fix, recapture.
4. Show them the frame sheet and, if you can publish web pages, a live preview of the act (`python tools/make_preview.py
   --steps a-b`, see `talk-motion-menu` §6) so they can watch the motion and hear the sounds. Translate their reactions into
   changes. **Checkpoint**, then the next act.
Showstoppers they picked become custom scenes (`talk/scenes/*.js`): build the Cinematic version first as a fallback, then follow
`talk-scene-builder` (references first, one beat at a time, frame-by-frame critique). Use library effects (`kit.fx`) inside them.

## Stage 4 · Cues and presenter notes

Follow `talk-voice-cues`. First pass: cues from the storyboard ("what the speaker says just before moving on"), 2–4 words,
several per step with `|`, none on slide 1. Move speaker notes into each step's `notes`. Character and video steps move on by
themselves. Tell them cues get *re-tuned from rehearsals* — the first guess is never the final one.

## Stage 5 · Characters (optional)

Only if they chose it in Stage 1. Follow `talk-characters-post`: they pick the video engine; you script short lines that hand
back to the speaker, confirm costs, generate, wire into `characters` and character steps, and test the handovers.

## Stage 6 · Set up their machine and rehearse

1. They run **setup.bat** (Windows) / **./setup.sh** (Mac/Linux). It recommends Whisper on the NVIDIA GPU, Whisper on the
   CPU, or cloud-only Scribe; they accept the recommendation unless they know better.
2. Presenter view → **System check**: pick the mic, set Boost until speech peaks in the green, test speech to text, optional
   Claude key for the AI cue judge. 3. **Rehearse** mode: full run-throughs, speaking naturally, clicking Next where they'd
   naturally move on. Tell them they can say **"note to Claude, …"** aloud for changes — you'll find them in the transcript.
4. After each run: `python tools/analyse_rehearsals.py --last 2` and follow `talk-rehearse-test` → report timing, list the
   notes-to-Claude back for confirmation before applying, and propose cue changes (table: slide · cue now · said? · options).

## Stage 7 · Show day

Run the `talk-rehearse-test` show-day checklist with them the day before (including: **press record on the wireless mic**,
copy check with `tools/check_copy.py`, mouse/clicker backup, F for full screen). Afterwards, `talk-characters-post` covers
cleaning up the recording, trimming, grading and subtitles.

## Keep a running log

Keep `talk/BUILD_NOTES.md`: decisions, the route, cue changes per rehearsal, what's left. It lets you (or another session)
pick up exactly where you left off.
