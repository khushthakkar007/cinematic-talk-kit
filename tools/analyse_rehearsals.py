"""Analyse rehearsal runs (made by the presenter view's Rehearse mode) and suggest voice cues.

    python tools/analyse_rehearsals.py                  # every run in rehearsals/runs
    python tools/analyse_rehearsals.py --last 2         # the latest two
    python tools/analyse_rehearsals.py --json out.json  # also write the analysis as JSON (for Claude)

Prints: total vs target per run, the slowest slides, "note to Claude" instructions said aloud, and for each slide change the
cue now in talk.json, whether the speaker actually said it, and candidate phrases they DID say just before moving on
(phrases repeated across runs rank first). Cue words that are said right before the change are what make voice cues reliable.
"""
import argparse, glob, json, os, re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(KIT, "rehearsals", "runs")
STOP = set("a an the and or but so to of in on at for is it this that we you i our your be are was with as by from they there then now just like um uh okay ok right".split())
norm = lambda s: re.sub(r"[^a-z0-9' ]+", " ", s.lower()).split()
mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"


def said(phrase, text):
    p, t = norm(phrase), norm(text)
    if not p: return 0.0
    best = 0.0
    for i in range(max(1, len(t) - len(p) + 1)):
        best = max(best, SequenceMatcher(None, " ".join(p), " ".join(t[i:i + len(p)])).ratio())
    return best


def candidates(text, n_max=4):
    """2- to 4-word phrases from the last ~18 words before the change, each with how close to the change it ended (1 = last words)."""
    w = norm(text)[-18:]
    out = {}
    for n in range(2, n_max + 1):
        for i in range(len(w) - n + 1):
            g = w[i:i + n]
            if g[0] in STOP or g[-1] in STOP: continue
            out[" ".join(g)] = max(out.get(" ".join(g), 0), (i + n) / len(w))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--last", type=int); ap.add_argument("--json"); a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(RUNS, "*.json")))
    if a.last: files = files[-a.last:]
    runs = []
    for f in files:
        try: runs.append(json.load(open(f, encoding="utf-8")))
        except Exception: pass
    runs = [r for r in runs if r.get("total", 0) > 60]
    if not runs: print("No rehearsal runs longer than a minute in rehearsals/runs yet."); return
    try: talk = json.load(open(os.path.join(KIT, "talk", "talk.json"), encoding="utf-8"))
    except Exception: talk = {"steps": []}
    target = round((talk.get("target_minutes") or runs[-1].get("target", 960) / 60) * 60)
    report = {"target": target, "runs": [], "notes_to_claude": [], "cues": []}
    print(f"\n== Runs (target {mmss(target)}) ==")
    for r in runs:
        slow = sorted(r.get("slides", []), key=lambda s: -s.get("secs", 0))[:5]
        d = r["total"] - target
        print(f"{r.get('label', r.get('id'))}: {mmss(r['total'])} ({'+' if d > 0 else '-'}{mmss(abs(d))}) · {r.get('wpm', 0)} wpm · slowest: " + ", ".join(f"{s['name']} {mmss(s['secs'])}" for s in slow))
        report["runs"].append({"label": r.get("label"), "total": r["total"], "wpm": r.get("wpm"), "slowest": slow})
        for e in r.get("segments", []):
            if re.search(r"note (for|to) (claude|cloud|clawed)", e.get("text", ""), re.I):
                # include the next line or two, the instruction often runs on
                i = r["segments"].index(e); txt = " ".join(x.get("text", "") for x in r["segments"][i:i + 3])
                report["notes_to_claude"].append({"run": r.get("label"), "at": mmss(e.get("t0", 0)), "text": txt})
    if report["notes_to_claude"]:
        print("\n== Notes to Claude said aloud ==")
        for n in report["notes_to_claude"]: print(f"[{n['run']} {n['at']}] {n['text']}")
    # cue check: for each change into step X, what was said just before, vs the cue on the step before X
    steps = talk.get("steps", []); cue_of = {}
    for i, s in enumerate(steps):
        if i + 1 < len(steps): cue_of[steps[i + 1].get("name")] = (s.get("name"), s.get("cue", ""))
    before = defaultdict(list)
    for r in runs:
        for t in r.get("transitions", []):
            if t.get("how") == "back": continue
            before[re.sub(r"^\d+\.\s*", "", t.get("to", ""))].append(t.get("before", ""))   # run logs number the slides: "7. Name"
    print("\n== Cues: what you actually said before each change ==")
    for name, texts in before.items():
        frm, cue = cue_of.get(name, ("?", ""))
        phrases = [c.strip() for c in (cue or "").split("|") if c.strip()]
        hits = sum(1 for t in texts if phrases and max(said(p, t) for p in phrases) >= 0.8)
        score = Counter()
        for t in texts:
            for ph, near in candidates(t).items(): score[ph] += 1 + near   # said in more runs first, then said closer to the change
        sugg = [p for p, k in score.most_common(14) if not any(said(p, q) > 0.9 for q in phrases)][:4]
        status = "no cue (click)" if not phrases else f"said in {hits}/{len(texts)} runs"
        print(f"→ {name}\n   cue now: {cue or '-'}  [{status}]\n   you said: \"…{texts[-1][-90:]}\"\n   candidates: {', '.join(sugg) or '-'}")
        report["cues"].append({"to": name, "from_step": frm, "cue": cue, "hits": hits, "runs": len(texts), "said_before": texts, "candidates": sugg})
    if a.json:
        json.dump(report, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(f"\nwrote {a.json}")


if __name__ == "__main__":
    main()
