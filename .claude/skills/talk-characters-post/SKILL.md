---
name: talk-characters-post
description: AI guest characters for cinematic-talk-kit shows with the speaker's choice of voice and video engine (scripting, voice, lip-synced clips, wiring, handovers), plus turning the filmed talk into a finished video - voice cleanup, trimming, colour grading and subtitles.
---

# Characters and post-production

Kit: https://github.com/khushthakkar007/cinematic-talk-kit

## Part 1 · AI guest characters

Characters are short video clips of a "guest" (e.g. a historical thinker) who asks the speaker a question, reacts, or hands over.
They play full screen or in a corner, with subtitles, and the show moves on by itself when they finish.

### Rules (always)
- **No copyrighted characters**, mascots or living people. Historical public-domain figures are fine as clearly *AI-recreated*
  characters. Never write a line that puts real opinions in a real person's mouth as fact.
- **Ask before every paid generation** and say what it costs (credits/$). Generate one take, review, then decide. Never retry
  silently — a retry is a second charge.
- Keep originals of everything (audio, video) in `talk/media/characters/<who>/_source/`.

### Step 1 · Pick the engines (the speaker chooses)
Ask which they have access to; recommend from what's connected in this session (check your tools/connectors first).

| Need | Options (examples, not endorsements) |
|---|---|
| Portrait still | Any image model they use (Kling, Midjourney, DALL·E/GPT-image, Imagen, Flux, Firefly), or a public-domain painting |
| Voice | ElevenLabs (voice design + TTS), OpenAI TTS, Azure/Google TTS, PlayHT, or *their own recording / a friend's* |
| Talking video | Audio-driven lip-sync / avatar: Kling (lip-sync or omni-reference), HeyGen, Hedra, D-ID, Synthesia, Runway (Act-One / lip-sync), Veo/Sora with dialogue, or open source (e.g. LivePortrait/SadTalker locally) |

If only a still + voice are possible, a slow push on the portrait (`image` pattern) with the audio as a `video` (or a simple
waveform) still works — say so honestly rather than overselling.

### Step 2 · Script
Write the lines with the speaker, in the talk's flow (from the storyboard):
- ≤ ~25 s each (≈ 60 words). Ask a question or hand back with the speaker's name, so the speaker has an obvious next line.
- One clip per beat. Consecutive clips with no speaker line between become **consecutive character steps** (they chain automatically).
- Spell names phonetically *for the voice* where needed (e.g. "Kush" in the TTS text) but correctly in `line` (subtitles).

### Step 3 · Voice
- Designing a voice: *describe* it (age, accent, warmth, pace, timbre) — don't name a real person (many tools block it, rightly).
  Generate 2–3 previews, let the speaker pick, save the voice, then generate every line with that same voice.
- Normalise each line to about -16 LUFS so clips match the speaker's level: `ffmpeg -i in.wav -af loudnorm=I=-16:TP=-1.5 out.wav`.

### Step 4 · Video
- Feed the portrait + the line's audio to the chosen lip-sync engine; 16:9, ≥ 1080p, neutral background or matching the stage.
- Ask for subtle motion (blinks, breathing, small head turns); avoid big gestures that loop badly.
- If the engine makes its own audio, replace it with the chosen voice line where the tool allows, or re-sync.
- Export H.264 MP4, AAC audio: `ffmpeg -i clip.mov -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart out.mp4`.
  Trim dead air at both ends so handovers are tight.

### Step 5 · Wire it in
```jsonc
"characters": { "guide": { "name": "The Guide", "clips": {
   "intro": { "src": "media/characters/guide/intro.mp4", "line": "Exact subtitle text." } } } },
"steps": [ …, { "name": "The guide arrives", "act": 1, "pattern": "character", "who": "guide", "clip": "intro" }, … ]
```
Set the cue on the step *before* the character to the speaker's lead-in ("a friend from Athens"). Add the character's name to
`vocabulary`. Test: the clip plays, subtitles show, music ducks, listening pauses, it moves on when done, and clip→clip handovers
crossfade with no gap. Run `talk-rehearse-test`'s build loop.

## Part 2 · The filmed talk → finished video

Common case: a camera on a tripod filmed the room; the clean mic recording may or may not exist. Tools in `tools/post/`
(need ffmpeg; Python packages noted in each file).

1. **Audio first.** If the wireless mic recorded, use that track (align by clapping or with cross-correlation). If not, rescue the
   camera audio: `python tools/post/clean_voice.py talk.mp4 --start 10:39.6 --end 32:43.5` → isolates the voice (DeepFilterNet, free,
   runs locally), evens out the level, -16 LUFS. Run at a moderate strength (default attenuation limit 15 dB): full strength makes
   words mushy. Paid alternatives if it's not enough: ElevenLabs Voice Isolator, Adobe Podcast Enhance — ask first.
2. **Find start and end** from a transcript (the speaker's first words, the handover) and trim **without re-encoding**:
   `python tools/post/trim_video.py talk.mp4 --start 10:39.6 --end 32:43.5 --audio clean_voice.m4a` (cuts on a keyframe, keeps 4K quality,
   swaps in the clean audio in sync). Long copies on a linked laptop: give them the command in a `.bat` to double-click.
3. **Colour grade.** Goal for stage talks: the screen pops, the room sits back, the speaker stays lit. In CapCut/DaVinci/Premiere:
   duplicate the clip on the track above, mask the duplicate to the projector screen (feather 3–5), grade only the duplicate.
   Grade the screen by **colour (HSL: raise saturation, lower luminance of its dominant hues)** rather than brightness/blacks —
   brightness changes darken the speaker whenever they walk in front of the screen. For moments where they stand in front of it,
   add a cut-out of the speaker (Remove background) on a third track. A locked-off camera means one static mask works for the whole talk.
4. **Subtitles:** `python tools/post/make_subtitles.py clean_voice.m4a` → SRT timed to the trimmed video, with the characters' lines
   taken word-perfect from talk.json and vocabulary spellings fixed. Skim it: names, numbers, and the Q&A (audience voices are rough).
   CapCut: Text → Import captions → the .srt.
