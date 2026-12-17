"""Rescue quiet or noisy speech from a camera/room recording: isolate the voice, even it out, bring it to video loudness.

    python tools/post/clean_voice.py recording.mp4 [--start 10:39.6 --end 32:43.5] [--strength 15] [--out clean_voice.m4a]

--strength is how far background noise is pushed down, in dB (15 = natural; 100 = maximum, can make words mushy).
Needs ffmpeg and:  pip install deepfilternet torch torchaudio   (first run downloads the DeepFilterNet3 model).
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np

def secs(t):
    p = [float(x) for x in str(t).split(":")]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--start"); ap.add_argument("--end")
ap.add_argument("--strength", type=float, default=15); ap.add_argument("--out", default="clean_voice.m4a"); a = ap.parse_args()
try:
    import torch
    from df.enhance import init_df, enhance
except ImportError:
    sys.exit("Needs DeepFilterNet: pip install deepfilternet torch torchaudio")
tmp = tempfile.mkdtemp(); raw = os.path.join(tmp, "raw.wav"); den = os.path.join(tmp, "den.wav")
cut = (["-ss", str(secs(a.start))] if a.start else []) + (["-to", str(secs(a.end))] if a.end else [])
subprocess.run(["ffmpeg", "-y", "-v", "error", *cut, "-i", a.src, "-vn", "-ac", "1", "-ar", "48000", raw], check=True)
import scipy.io.wavfile as W
sr, x = W.read(raw); x = x.astype(np.float32) / 32768
model, state, _ = init_df(post_filter=True)
out, CH = [], sr * 30
for i in range(0, len(x), CH):
    y = enhance(model, state, torch.from_numpy(x[i:i + CH + sr]).unsqueeze(0), atten_lim_db=a.strength).squeeze(0).numpy()
    out.append(y[:min(CH, len(x) - i)]); print(f"\r  cleaned {min(len(x), i + CH) / sr / 60:.1f} of {len(x) / sr / 60:.1f} min", end="", flush=True)
print(); W.write(den, sr, (np.clip(np.concatenate(out), -1, 1) * 32767).astype(np.int16))
chain = "highpass=f=80,acompressor=threshold=-24dB:ratio=3:attack=10:release=200:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=9"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", den, "-af", chain, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "256k", a.out], check=True)
print("Saved", a.out, "(use trim_video.py --audio with the same --start to put it under the picture)")
