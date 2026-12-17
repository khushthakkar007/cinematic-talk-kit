"""Check talk/talk.json before a rehearsal or the show:  python tools/check_talk.py  [path/to/talk.json]
Errors (the show would break or look wrong) and warnings (worth a look). Exit code 1 if there are errors."""
import json, os, re, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(KIT, "talk", "talk.json")
BASE = os.path.join(KIT, "talk")   # media paths in talk.json are relative to the talk/ folder (drafts too)
PATTERNS = {"title", "act", "statement", "quote", "bullets", "compare", "logos", "image", "split", "stat", "bars", "timeline", "end", "video", "character"}
NEEDS = {"title": ["title"], "statement": ["text"], "quote": ["text"], "bullets": ["items"], "compare": ["left", "right"], "logos": ["logos"], "image": ["src"],
         "split": ["src"], "stat": ["value"], "bars": ["bars"], "timeline": ["events"], "video": ["src"], "character": ["who"]}
# effect and sound names are read from the engine so this list never drifts
_eng = open(os.path.join(KIT, "show", "index.html"), encoding="utf-8").read()
_fxblock = _eng[_eng.find("const FX = {"):_eng.find("function runFx")]
FX = set(re.findall(r"^  (\w+)\(tl, t, root", _fxblock, re.M))
_sb = _eng[_eng.find("const sfx = (() =>"):_eng.find("const SHAPES")]
SFX = set(re.findall(r"^    (\w+): mk\(", _sb, re.M))
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
err, warn = [], []
try:
    T = json.load(open(PATH, encoding="utf-8"))
except Exception as e:
    print(f"ERROR  can't read {PATH}: {e}"); sys.exit(1)
custom = set()
for f in T.get("custom_scenes", []):
    p = os.path.join(BASE, f)
    if not os.path.isfile(p): err.append(f"custom scene file missing: {f}")
    else: custom |= set(re.findall(r"registerScene\(\s*[\"']([\w-]+)", open(p, encoding="utf-8").read()))
def media_ok(where, src):
    if not src or re.match(r"^(https?:|data:)", src): return
    if not os.path.isfile(os.path.join(BASE, src)): err.append(f"{where}: file not found: {src}")
names, acts = set(), T.get("acts") or []
chars = T.get("characters") or {}
for who, c in chars.items():
    for k, cl in (c.get("clips") or {}).items():
        media_ok(f"character {who}.{k}", cl.get("src"))
        if not cl.get("line"): warn.append(f"character {who}.{k}: no line text (needed for subtitles)")
steps = T.get("steps") or []
if not steps: err.append("no steps")
prev_cue = None
for i, s in enumerate(steps, 1):
    w = f"step {i} ({s.get('name', '?')})"; p = s.get("pattern")
    if p not in PATTERNS and p not in custom: err.append(f"{w}: unknown pattern '{p}'")
    for k in NEEDS.get(p, []):
        if not s.get(k): err.append(f"{w}: '{p}' needs '{k}'")
    if s.get("name") in names: err.append(f"{w}: duplicate name (names key the presenter notes and thumbnails)")
    names.add(s.get("name"))
    if not isinstance(s.get("act"), int) or not (1 <= s["act"] <= max(1, len(acts))): err.append(f"{w}: act must be 1..{len(acts)}")
    for k in ("src",): media_ok(w, s.get(k))
    for l in s.get("logos", []) or []: media_ok(w, l.get("src"))
    if p == "character":
        c = chars.get(s.get("who"))
        if not c: err.append(f"{w}: character '{s.get('who')}' isn't in characters")
        elif s.get("clip") not in (c.get("clips") or {}): err.append(f"{w}: clip '{s.get('clip')}' isn't in characters.{s.get('who')}.clips")
    auto = p in ("character", "video") and s.get("auto_next", True) and not s.get("loop")
    cue = (s.get("cue") or "").strip()
    if i < len(steps) and not cue and not auto and i > 1: warn.append(f"{w}: no cue (fine if you'll click here)")
    for ph in [c.strip() for c in cue.split("|") if c.strip()]:
        if len(ph.split()) == 1 and len(ph) <= 4: warn.append(f"{w}: cue '{ph}' is one short word: it will fire on passing mentions")
        if len(ph.split()) > 6: warn.append(f"{w}: cue '{ph}' is long: speakers rarely say 7+ words exactly; use 2 to 4 words")
    if s.get("reveal") == "one-by-one":
        n = len(s.get("items") or s.get("events") or s.get("bars") or [])
        if len(s.get("cues") or []) < n - 1: warn.append(f"{w}: reveal one-by-one has {n} items but {len(s.get('cues') or [])} 'cues' (need {n - 1})")
    nparts = len(s.get("items") or s.get("events") or s.get("bars") or []) if s.get("reveal") == "one-by-one" else 0
    for f in s.get("fx") or []:
        if not isinstance(f, dict) or not f.get("name"): err.append(f"{w}: each fx needs a name, e.g. {{\"name\": \"glow\"}}"); continue
        if f["name"] not in FX: err.append(f"{w}: unknown fx '{f['name']}' (known: {', '.join(sorted(FX))})")
        if isinstance(f.get("sound"), str) and f["sound"] not in SFX: err.append(f"{w}: fx '{f['name']}' sound '{f['sound']}' unknown (known: {', '.join(sorted(SFX))})")
        if f.get("part") is not None and (not isinstance(f["part"], int) or f["part"] < 0 or f["part"] >= max(1, nparts)):
            err.append(f"{w}: fx '{f['name']}' part {f['part']} is out of range (this step has {nparts or 'no'} reveal beats, numbered from 0)")
    if s.get("palette") is not None and not (isinstance(s["palette"], list) and len(s["palette"]) == 2 and all(isinstance(c, str) and HEX.match(c) for c in s["palette"])):
        err.append(f"{w}: palette must be two hex colours, e.g. [\"#ffb36b\", \"#ff7aa8\"]")
    if p == "bullets" and len(s.get("items") or []) > 6: warn.append(f"{w}: {len(s['items'])} bullets: split it or use reveal one-by-one")
    if len(str(s.get("text", ""))) > 160: warn.append(f"{w}: long text ({len(s['text'])} chars): one idea per scene")
for e in err: print("ERROR  " + e)
for x in warn: print("warn   " + x)
print(f"{len(steps)} steps · {len(err)} errors · {len(warn)} warnings")
sys.exit(1 if err else 0)
