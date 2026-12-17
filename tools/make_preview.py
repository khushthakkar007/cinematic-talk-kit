"""Build a self-contained preview of the show for sharing as a web page (e.g. a Claude artifact) or any static host.

    python tools/make_preview.py                  -> preview/  (index.html + talk/talk.json + only the media and scenes it uses)
    python tools/make_preview.py --steps 1-6      -> just those steps (1-based, as check_talk numbers them), e.g. one act
    python tools/make_preview.py --out somewhere --title "My talk preview"

The preview loads Three.js and GSAP from the jsDelivr CDN instead of show/lib, and reads talk/talk.json next to it.
Voice cues and the presenter view need the local server, so in a preview you move with Space / arrows / click.
It prints the file list (for an artifact publish: the page is index.html, every other file goes in `files`)."""
import argparse, json, os, re, shutil, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(KIT, "preview")); ap.add_argument("--steps", default=None); ap.add_argument("--title", default=None)
ap.add_argument("--talk", default=os.path.join(KIT, "talk", "talk.json"))
a = ap.parse_args()
TALK_DIR = os.path.dirname(os.path.abspath(a.talk))
T = json.load(open(a.talk, encoding="utf-8"))
if a.steps:
    lo, _, hi = a.steps.partition("-"); lo, hi = int(lo), int(hi or lo)
    T["steps"] = T["steps"][lo - 1:hi]
VER = {"three": "0.186.0", "gsap": "3.15.1"}   # match show/lib (r186, 3.15)
html = open(os.path.join(KIT, "show", "index.html"), encoding="utf-8").read()
m = re.search(r'<script type="importmap">.*?</script>', html, re.S)
if not m: sys.exit("show/index.html has no import map")
cdn = ('<script type="importmap">{ "imports": { '
       f'"three": "https://cdn.jsdelivr.net/npm/three@{VER["three"]}/build/three.module.js", '
       f'"three/addons/": "https://cdn.jsdelivr.net/npm/three@{VER["three"]}/examples/jsm/", '
       f'"gsap": "https://cdn.jsdelivr.net/npm/gsap@{VER["gsap"]}/index.js", "gsap/": "https://cdn.jsdelivr.net/npm/gsap@{VER["gsap"]}/" '
       '} }</script>')
html = html[:m.start()] + cdn + html[m.end():]
html = html.replace('Q.get("talk") || "../talk/talk.json"', 'Q.get("talk") || "talk/talk.json"')
title = a.title or (T.get("title") or "Talk") + " preview"
html = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1)
if os.path.isdir(a.out): shutil.rmtree(a.out)
os.makedirs(os.path.join(a.out, "talk"))
open(os.path.join(a.out, "index.html"), "w", encoding="utf-8").write(html)
used = set(T.get("custom_scenes") or [])
def media(v):
    if isinstance(v, str) and re.match(r"^media/", v): used.add(v)
    elif isinstance(v, dict): [media(x) for x in v.values()]
    elif isinstance(v, list): [media(x) for x in v]
media(T.get("steps")); media(T.get("music"))
whos = {s.get("who") for s in T["steps"] if s.get("pattern") == "character"}
T["characters"] = {k: v for k, v in (T.get("characters") or {}).items() if k in whos}; media(T["characters"])
files, missing = ["talk/talk.json"], []
for rel in sorted(used):
    src = os.path.join(TALK_DIR, rel)
    if not os.path.isfile(src): missing.append(rel); continue
    dst = os.path.join(a.out, "talk", rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); files.append("talk/" + rel)
json.dump(T, open(os.path.join(a.out, "talk", "talk.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
size = sum(os.path.getsize(os.path.join(a.out, f)) for f in files) / 1e6
print(f"preview: {a.out}  ({len(T['steps'])} steps, {len(files)} files besides index.html, {size:.1f} MB)")
for f in files: print("  " + f)
if missing: print("missing (not copied): " + ", ".join(missing))
