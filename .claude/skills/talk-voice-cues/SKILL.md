---
name: talk-voice-cues
description: Voice cues for cinematic-talk-kit shows - choosing cue phrases the speaker actually says, multi-phrase cues, mic and Boost setup, Whisper (GPU/CPU) vs ElevenLabs Scribe, the optional Claude cue judge, and fixing cues that misfire. Use when setting or tuning cues or debugging listening.
---

# Voice cues

The presenter view listens to the speaker and presses Next when they say the cue for the current step. Done well, the talk
feels like magic; done badly, slides jump early or never move. **Cues are found in rehearsals, not invented at a desk.**
Kit: https://github.com/khushthakkar007/cinematic-talk-kit

## How listening works (presenter.html)

- Mic → rolling ~2.8 s window, transcribed every ~350 ms by the chosen engine; the last two reads are joined.
- Each phrase in the step's cue (`"phrase one|phrase two"`) is fuzzy-matched against what was heard; **any one ≥ 0.8 fires**.
- After firing: 1.5 s cooldown. Listening pauses while a character/video speaks (so the clip can't trigger cues) and in Rehearse mode
  (rehearsals record instead; the speaker clicks).
- Optional **Claude judge** (needs an Anthropic key in System check; model claude-haiku-5-5, forced `decide` tool): every couple of
  seconds it reads the last ~15 s, the cue, the next scene's name and the speaker's notes, and advances when it's ≥ 75% sure the
  speaker has made the point in their own words. It catches paraphrases; the fuzzy matcher catches exact phrases fast.
- A step with an empty cue is click-only (the presenter says so). Mouse, keyboard and clicker always work as backup.

## Choosing cue phrases (the rules that made it work)

1. **Use words the speaker says *just before* they'd move on** — the last sentence on the current scene, or the first words of the
   segue. Take them from rehearsal transcripts (`python tools/analyse_rehearsals.py` lists candidates said right before each change).
2. **2–4 words, distinctive.** One short word ("vector", "weights") is OK only if it never comes up earlier on that scene.
   7+ word cues almost never match — people don't repeat sentences exactly.
3. **Several phrases per cue** with `|`: the scripted line, plus what they actually said in run A, plus run B. Order doesn't matter.
4. **Danger check: phrases they say at the *start* of the scene skip it immediately.** E.g. opening a scene with "So what does this
   mean?" when the cue for that scene is "what it means". Search the transcript for each phrase *on the same scene before the change*.
5. **No cue on the first slide** (they click to start) and none on steps that move on by themselves (characters, videos).
6. **Keep cue phrases out of `vocabulary`.** Priming speech to text with whole cue lines makes it "hear" them. Also keep out short
   acronyms that sound like common words (one talk's "AEMO" turned every "AI" into "AEMO").
7. **Names in cues need vocabulary:** if the cue is "a friend from Athens", add "Athens" to vocabulary.
8. Present the cue table to the speaker as: *slide change · cue now · said in which runs · options* and let them choose. Apply only
   what they pick; record it in BUILD_NOTES.

## Mics and levels (System check)

- Pick the actual mic (wireless receivers like DJI often show as "USB audio"). **Boost** opens at +14 dB each session: raise until
  normal speech peaks in the green; a quiet receiver may need more. Test with "Say a sentence".
- Lavalier/wireless beats laptop mics by a mile (room echo kills recognition). Keep the receiver plugged in directly, not via a hub.
- Remind the speaker: **the wireless mic's own record button is separate** — press it on the day if they want a clean recording.

## Speech-to-text engines (setup chooses per machine)

| Engine | When | Notes |
|---|---|---|
| Whisper on the NVIDIA GPU (small.en, float16) | NVIDIA card present | Fastest (~150–300 ms), free, offline. setup installs CUDA libs via pip and tells Windows to run the browser on the NVIDIA card. |
| Whisper on the CPU (base.en or tiny.en, int8) | No NVIDIA card; 8 GB+ RAM | Free, offline, ~0.5–1 s; fine for cues with distinctive phrases. Apple Silicon is fine. |
| ElevenLabs Scribe (v3/v2) through the local server | Low-spec machine, or best accuracy | Needs internet + their ElevenLabs key (stored in their browser only, sent per request). Falls back to Whisper if installed. |

`setup.bat reconfigure` / `./setup.sh reconfigure` switches. The model is downloaded into `native/models` so the day needs no internet.
The System check shows which engine and chip are in use; if an NVIDIA machine shows "CPU", update the NVIDIA driver and rerun setup.

## When cues misbehave

| Symptom | Likely cause → fix |
|---|---|
| Never fires though they said it | Phrase too long / they paraphrase → add their actual words as another `|` phrase; check the mic level; turn on the Claude judge |
| Fires too early | Phrase said earlier on the scene → replace with something said only at the end; avoid one-word cues |
| Skips a whole scene | The next scene's cue is said at the start of that scene (rule 4) |
| Fires during a character clip | Listening should pause while `speaking` — check the clip is a `character`/`video` step, not a plain `<video>` in a custom scene |
| "Nothing heard" | Wrong mic selected, Boost too low, server not running (setup window closed), or Scribe key missing on a cloud-only machine |
| Slow to react | CPU Whisper on a weak machine → use Scribe, or shorter distinctive phrases so the first read matches |
