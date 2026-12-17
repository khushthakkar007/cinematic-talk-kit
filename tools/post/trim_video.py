"""Cut the talk out of a long recording without re-encoding (full quality, runs at disk speed), optionally swapping in clean audio.

    python tools/post/trim_video.py recording.mp4 --start 10:39.6 --end 32:43.5 [--audio clean_voice.m4a] [--out talk_trimmed.mp4]

The cut starts on the last keyframe at or before --start (so it begins cleanly); the clean audio (made by clean_voice.py with the
same --start) is lined up to that exact frame. Needs ffmpeg and ffprobe on the PATH.
"""
import argparse, json, subprocess, sys

def secs(t):
    p = [float(x) for x in str(t).split(":")]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--start", required=True); ap.add_argument("--end", required=True)
ap.add_argument("--audio"); ap.add_argument("--out"); a = ap.parse_args()
s, e = secs(a.start), secs(a.end)
pk = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", f"{max(0, s - 10)}%{s + 0.1}", "-show_entries",
                     "packet=pts_time,flags", "-of", "json", a.src], capture_output=True, text=True, check=True)
keys = [float(p["pts_time"]) for p in json.loads(pk.stdout).get("packets", []) if "K" in p.get("flags", "") and p.get("pts_time") and float(p["pts_time"]) <= s + 1e-3]
k = max(keys) if keys else s
out = a.out or a.src.rsplit(".", 1)[0] + "_trimmed.mp4"
cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{k:.3f}", "-to", f"{e:.3f}", "-i", a.src]
if a.audio:
    lead = k - s   # clean audio starts at --start; the video starts at the keyframe k <= start
    cmd += (["-itsoffset", f"{-lead:.3f}"] if lead else []) + ["-i", a.audio, "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
else:
    cmd += ["-map", "0:v:0", "-map", "0:a:0?"]
cmd += ["-c", "copy", "-tag:v", "hvc1" if "hevc" in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", a.src], capture_output=True, text=True).stdout else "avc1", "-movflags", "+faststart", out]
print(f"Cutting {k:.2f}s → {e:.2f}s ({(e - k) / 60:.1f} min, starts {s - k:.2f}s before your start, on a keyframe)…")
subprocess.run(cmd, check=True); print("Saved", out)
