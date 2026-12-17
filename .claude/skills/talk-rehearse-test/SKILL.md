---
name: talk-rehearse-test
description: Testing and rehearsal loop for cinematic-talk-kit shows - build checks, frame-by-frame review, running and analysing rehearsals (timing, notes-to-Claude, cue suggestions), applying changes safely to the presenting computer, and the show-day checklist.
---

# Rehearse and test

Two loops: a **build loop** (does the show render and run correctly?) and a **rehearsal loop** (does the *talk* work: timing,
cues, flow?). Never hand over a change you haven't seen running.
Kit: https://github.com/khushthakkar007/cinematic-talk-kit

## Build loop (after every change)

1. `python tools/check_talk.py` — fix every ERROR; read the warnings (missing cues, long text, reveal counts).
2. Start the server without speech: `python native/server.py --engine none --open none` (port 8080).
3. `node tools/capture.cjs --review review/` → each step at 25%, 60% and 100% of its entrance. **Look at the frames**: overlapping
   elements, text too small (< ~1.3cqw), clipped words, empty halves, contrast on images, highlight on the right words, act colours.
   For one scene in detail: `--step "Name" --at 0.1,0.3,0.5,0.8,1`.
4. Click through live once (Space forward, ← back) and confirm every step reverses cleanly and videos/characters stop on Back.
5. `node tools/capture.cjs` → refreshes `talk/thumbs` for the presenter's slide list.
6. Show the speaker a contact sheet of the frames, not a description.

(Playwright: `npm i -D playwright && npx playwright install chromium` in the kit, or run captures in your own workspace.)

## Rehearsal loop

The speaker opens the presenter view → **Rehearse**, names the run, speaks naturally and clicks Next where they'd naturally move
on (voice cues are off while rehearsing; the clicks *are* the data). On the show window, **R** shows a small panel (run name,
timer, Start/Stop, Next/Back) so they can rehearse from the show screen. Runs save to `rehearsals/runs/<id>.{json,md,wav}`.

They can speak instructions into the run: **"Note to Claude, …"** — e.g. "note to Claude, combine those two guest clips".

After a run:
```
python tools/analyse_rehearsals.py --last 2 --json /tmp/analysis.json
```
Then report, in this order:
1. **Notes to Claude** found in the transcript — quote each with its time and slide, say what you understand it to mean and what
   you'd change. **Clarify and wait for a yes before applying** ("come back to me and clarify" is the norm, not the exception).
2. **Timing:** total vs target, slowest scenes, words per minute. Suggest specific cuts for the top 3 overruns (what to drop/say shorter).
3. **Cues:** a table — slide change · cue now · said in N/M runs · options from what they actually said (from the analysis). Flag the
   danger cases (phrase said at the start of the next scene). Let them pick; apply exactly what they pick; log it in BUILD_NOTES.
4. Skipped sections are fine ("I skipped the ending, use run 4 for that") — merge evidence across runs per slide.

## Applying changes to the presenting computer

- Edit in the kit; run the build loop; then copy to their machine. **Verify the copy** — copies can report success and still leave the
  old file (this happened twice in one project):
  `python tools/check_copy.py --manifest > manifest.txt` here, `python tools/check_copy.py --verify manifest.txt` there, or compare folders.
- Tell them to reload both windows (or rerun setup). Notes typed in the presenter are in `talk/notes.json` — don't overwrite it.
- Long jobs on a linked laptop (renders, big copies) can be cut off by command time limits: hand them a `.bat`/`.sh` to double-click.

## Show-day checklist (go through it the day before)

- [ ] Final rehearsal done within target; cue table settled; `check_talk.py` clean; thumbnails refreshed
- [ ] Copy verified on the presenting computer; setup.bat run once there; System check all green (mic, speech to text, GPU)
- [ ] Display set to **Extend**, show window on the projector, **F** for full screen; presenter view on the laptop screen
- [ ] Mic: fresh batteries/charged; receiver plugged in directly; Boost set in the room; **press record on the wireless mic** if
      they want a clean recording (the presenter's listening doesn't record in Present mode)
- [ ] Sound: laptop volume up, room audio connected, music level set (Settings ⚙), test a character clip in the room
- [ ] Backups: clicker works; mouse left-click = next, right-click = back; keyboard Space/←
- [ ] Notifications off (Focus/Do Not Disturb), power plugged in, sleep disabled, other apps closed
- [ ] Internet only needed for Scribe or the Claude judge — know which, and test the venue Wi-Fi
- [ ] A camera on a tripod if they want the talk filmed (then `talk-characters-post` for the edit)
