"""Subtitles (SRT) for the trimmed talk video, from its clean audio, with the characters' lines word-perfect from talk.json.

    python tools/post/make_subtitles.py clean_voice.m4a [--model small.en] [--out talk.srt]

Transcribes with faster-whisper (word timings), finds each character line from talk.json in order (their audio comes through room
speakers and transcribes badly) and replaces it with the exact text, labelled "Name:"; fixes vocabulary spellings; groups words into
captions of at most two ~42-character lines and ~1-6 s. Skim the result: names, numbers and audience questions.
Needs: pip install faster-whisper (and ffmpeg).
"""
import argparse, difflib, json, os, re, subprocess, tempfile
import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--model", default="small.en"); ap.add_argument("--out", default="talk.srt")
ap.add_argument("--talk", default=os.path.join(KIT, "talk", "talk.json")); a = ap.parse_args()
T = json.load(open(a.talk, encoding="utf-8")) if os.path.exists(a.talk) else {}
from faster_whisper import WhisperModel
wav = os.path.join(tempfile.mkdtemp(), "a.wav")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "16000", wav], check=True)
import scipy.io.wavfile as W
_, x = W.read(wav); x = x.astype(np.float32) / 32768
vocab = [T.get("speaker", "")] + T.get("vocabulary", []) + [c.get("name", "") for c in (T.get("characters") or {}).values()]
model = WhisperModel(a.model, device="auto", compute_type="int8")
segs, _ = model.transcribe(x, beam_size=3, word_timestamps=True, vad_filter=True, condition_on_previous_text=False,
                           initial_prompt=", ".join(v for v in vocab if v) or None)
words = [{"s": w.start, "e": w.end, "w": w.word.strip()} for s in segs for w in s.words if w.word.strip()]
print(f"{len(words)} words transcribed")
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower()).split()
# character lines in talk order (character steps), matched one after another so similar lines can't swap places
order = [(st.get("who"), st.get("clip")) for st in T.get("steps", []) if st.get("pattern") == "character"]
pos = 0
for who, clip in order:
    c = (T.get("characters") or {}).get(who, {}); cl = (c.get("clips") or {}).get(clip, {}); line = cl.get("line", "")
    if not line: continue
    tgt = norm(line); n = len(tgt); best = (0, None)
    for i in range(pos, len(words)):
        for L in (int(n * 0.6), int(n * 0.8), n, int(n * 1.2)):
            j = min(len(words), i + max(2, L)); cand = [t for w in words[i:j] for t in norm(w["w"])]
            r = difflib.SequenceMatcher(None, cand, tgt).ratio()
            if r > best[0]: best = (r, (i, j))
        if best[0] > 0.6 and i > best[1][0] + n: break
    if best[0] < 0.4: print(f"  couldn't find {c.get('name', who)} / {clip} (best {best[0]:.2f}) - left as heard"); continue
    i, j = best[1]; t0, t1 = words[i]["s"], words[j - 1]["e"]; toks = line.split(); tot = sum(len(t) + 2 for t in toks); acc = 0; new = []
    for k, t in enumerate(toks):
        s0 = t0 + (t1 - t0) * acc / tot; acc += len(t) + 2
        new.append({"s": s0, "e": t0 + (t1 - t0) * acc / tot, "w": t, "who": c.get("name", who) if k == 0 else None, "char": True})
    words[i:j] = new; pos = i + len(new)
    print(f"  {c.get('name', who)} / {clip}: matched at {t0 // 60:.0f}:{t0 % 60:04.1f} ({best[0]:.2f})")
fix = {re.escape(v.lower()): v for v in vocab if v and " " not in v}
caps, cur = [], []
for w in words:
    if cur:
        txt = " ".join(x["w"] for x in cur)
        if (w["s"] - cur[-1]["e"] > 0.7 or len(txt) + len(w["w"]) > 80 or cur[-1]["e"] - cur[0]["s"] > 5.5 or
                (re.search(r"[.?!…]$", cur[-1]["w"]) and len(txt) > 20) or w.get("char", False) != cur[-1].get("char", False) or w.get("who")):
            caps.append(cur); cur = []
    cur.append(w)
if cur: caps.append(cur)
def ts(v):
    h, v = divmod(v, 3600); m, v = divmod(v, 60); return f"{int(h):02d}:{int(m):02d}:{int(v):02d},{int(round((v % 1) * 1000)) % 1000:03d}"
def two(t):
    if len(t) <= 42: return t
    sp = [m.start() for m in re.finditer(" ", t)]; c = min(sp, key=lambda p: abs(p - len(t) // 2)); return t[:c] + "\n" + t[c + 1:]
out = []
for n, c in enumerate(caps):
    t = " ".join(x["w"] for x in c)
    if not c[0].get("char"):
        for k, v in fix.items(): t = re.sub(rf"\b{k}\b", v, t, flags=re.I)
    if c[0].get("who"): t = f"{c[0]['who']}: {t}"
    s, e = c[0]["s"], max(c[-1]["e"], c[0]["s"] + 1)
    if n + 1 < len(caps): e = min(e + 0.3, caps[n + 1][0]["s"] - 0.04)
    out.append(f"{n + 1}\n{ts(s)} --> {ts(e)}\n{two(t)}\n")
open(a.out, "w", encoding="utf-8").write("\n".join(out)); print(f"{len(caps)} captions → {a.out}")
