"""Turn a PowerPoint into a starting talk.json for the show.

    python tools/pptx_to_talk.py deck.pptx                 # writes talk/import/<deck>/slides.json + talk.draft.json, images to talk/media/images/
    python tools/pptx_to_talk.py deck.pptx --install       # also copies the draft over talk/talk.json (backs up the old one)

slides.json is everything found on each slide (titles, text with bullet levels, speaker notes, pictures, charts, tables), so
nothing is lost. talk.draft.json is a first guess at a faithful conversion: one scene per slide, a pattern picked from what is on
the slide, and the speaker notes as presenter notes. The guided-builder skill then reshapes it with the speaker.
Needs: pip install python-pptx
"""
import argparse, json, os, re, shutil, sys

try:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
    from pptx.util import Emu
except ImportError:
    sys.exit("python-pptx is missing: pip install python-pptx")

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = re.compile(r"^[\$€£]?\s?\d[\d,]*(\.\d+)?\s?(%|[kKmMbB]n?|x|×)?$")


def text_of(shape):
    out = []
    if not shape.has_text_frame: return out
    for p in shape.text_frame.paragraphs:
        t = "".join(r.text for r in p.runs).strip()
        if t: out.append({"text": t, "level": p.level})
    return out


def walk(shapes):
    for s in shapes:
        if s.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(s.shapes)
        else:
            yield s


def max_pt(shape):
    """Largest font size (pt) used in a text shape, or 0 if sizes are inherited."""
    best = 0
    if shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size: best = max(best, r.font.size.pt)
    return best


def save_blip(s, slide, img_dir, rel_dir, idx, info, sw, sh):
    """Pictures stored as image-filled shapes (Canva/Google Slides exports) or picture placeholders: save each once."""
    from pptx.oxml.ns import qn
    for blip in s._element.iter(qn("a:blip")):
        rid = blip.get(qn("r:embed"))
        if not rid: continue
        try:
            part = slide.part.related_part(rid)
        except Exception:
            continue
        area = (s.width or 0) * (s.height or 0) / max(1, sw * sh)
        aspect = (s.width or 1) / max(1, s.height or 1)
        if area < 0.006 or aspect > 8 or aspect < 0.125: continue        # icons, logos-in-corner, decorative strips
        key = part.partname
        if key in info["_seen"]: continue
        info["_seen"].add(key)
        ext = (part.content_type.split("/")[-1] or "png").replace("jpeg", "jpg").replace("svg+xml", "svg")
        if ext not in ("png", "jpg", "gif", "svg", "webp"): ext = "png"
        name = f"slide{idx:02d}_{len(info['pictures']) + 1}.{ext}"
        with open(os.path.join(img_dir, name), "wb") as f: f.write(part.blob)
        import hashlib
        info["pictures"].append({"src": f"{rel_dir}/{name}", "area": round(area, 3), "alt": getattr(s, "name", ""), "hash": hashlib.md5(part.blob).hexdigest()[:12],
                                 "left": round((s.left or 0) / sw, 3), "top": round((s.top or 0) / sh, 3)})
        return True
    return False


def slide_info(slide, idx, img_dir, rel_dir, sw, sh):
    info = {"index": idx, "layout": slide.slide_layout.name, "title": "", "subtitle": "", "body": [], "pictures": [], "charts": [], "tables": [], "notes": "", "big_numbers": [], "_seen": set()}
    has_title_ph = any(s.is_placeholder and s.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE) for s in walk(slide.shapes))
    title_shape = None
    if not has_title_ph:
        # decks built from text boxes: the title is the biggest text in the top 45% of the slide (ties: the highest)
        cands = [s for s in walk(slide.shapes) if s.has_text_frame and s.text_frame.text.strip() and (s.top or 0) < sh * 0.45 and len(s.text_frame.text.strip()) <= 80]
        if cands:
            title_shape = max(cands, key=lambda s: (max_pt(s), -(s.top or 0)))
            info["title"] = " ".join(title_shape.text_frame.text.split())
    for s in walk(slide.shapes):
        if s is title_shape: continue
        ph = s.placeholder_format.type if s.is_placeholder else None
        if ph in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE) and s.has_text_frame:
            info["title"] = s.text_frame.text.strip(); continue
        if ph == PP_PLACEHOLDER.SUBTITLE and s.has_text_frame:
            info["subtitle"] = s.text_frame.text.strip(); continue
        if save_blip(s, slide, img_dir, rel_dir, idx, info, sw, sh) and not (s.has_text_frame and s.text_frame.text.strip()):
            continue
        if getattr(s, "has_chart", False) and s.has_chart:
            ch = s.chart
            try:
                cats = list(ch.plots[0].categories)
                series = [{"name": se.name, "values": [v for v in se.values]} for se in ch.plots[0].series]
                info["charts"].append({"type": str(ch.chart_type), "title": ch.chart_title.text_frame.text if ch.has_title else "", "categories": [str(c) for c in cats], "series": series})
            except Exception:
                info["charts"].append({"type": "unknown"})
            continue
        if getattr(s, "has_table", False) and s.has_table:
            info["tables"].append([[c.text.strip() for c in r.cells] for r in s.table.rows]); continue
        for p in text_of(s):
            info["body"].append(p)
            if NUM.match(p["text"]) and len(p["text"]) <= 12: info["big_numbers"].append(p["text"])
    if slide.has_notes_slide:
        info["notes"] = slide.notes_slide.notes_text_frame.text.strip()
    info.pop("_seen")
    return info


def is_heading(t):
    """Canva-style subheadings: short ALL-CAPS lines, or short lines ending with a colon."""
    w = t.split()
    return 0 < len(w) <= 5 and ((t.upper() == t and any(c.isalpha() for c in t)) or t.endswith(":"))


def grouped(body):
    """Bullets with their detail: a subheading or level-0 line starts an item; following lines (or deeper levels) become its detail."""
    items, cur = [], None
    for b in body:
        t = b["text"]
        starts = cur is None or is_heading(t) or (b["level"] == 0 and not is_heading(cur["text"]) and not cur.get("_h"))
        if starts:
            cur = {"text": t.rstrip(":"), "_h": is_heading(t)}; items.append(cur)
        else:
            cur["detail"] = (cur.get("detail", "") + ("; " if cur.get("detail") else "") + t).strip()
    out = []
    for i in items:
        if i["_h"] and not i.get("detail"): continue        # a label with nothing under it (often a picture caption)
        out.append({"text": i["text"], "detail": i["detail"]} if i.get("detail") else i["text"])
    return out


def guess_step(info, act):
    """A first guess at a pattern for one slide (the faithful route). Everything is easy to change afterwards."""
    title, pics = info["title"], sorted(info.get("content_pictures", info["pictures"]), key=lambda p: -p["area"])
    norm_t = " ".join(title.lower().split())
    body = [b for b in info["body"] if " ".join(b["text"].lower().split()) != norm_t and b["text"].lower() not in norm_t.split()]   # the title again, or its words split over lines
    lines = [b["text"] for b in body]
    base = {"name": (title or (lines[0] if lines else f"Slide {info['index']}"))[:60], "act": act, "cue": "", "notes": info["notes"], "source_slide": info["index"]}
    lay = info["layout"].lower()
    if info["index"] == 1 or "title slide" in lay:
        return {**base, "pattern": "title", "title": title or (lines[0] if lines else ""), "subtitle": info["subtitle"] or (lines[1] if len(lines) > 1 else "")}
    if "section" in lay:
        return {**base, "pattern": "act", "title": title}
    if info["charts"] and info["charts"][0].get("categories"):
        c = info["charts"][0]; s0 = (c.get("series") or [{}])[0]
        bars = [{"label": cat, "value": v} for cat, v in zip(c["categories"], s0.get("values", [])) if v is not None]
        return {**base, "pattern": "bars", "title": title or c.get("title", ""), "bars": bars[:8]}
    if info["big_numbers"] and len(lines) <= 3:
        m = re.match(r"^([\$€£]?)\s?([\d,]*\.?\d+)\s?(.*)$", info["big_numbers"][0])
        label = " ".join(l for l in lines if l != info["big_numbers"][0]) or title
        return {**base, "pattern": "stat", "prefix": m.group(1) if m else "", "value": m.group(2) if m else info["big_numbers"][0], "suffix": m.group(3) if m else "", "label": label, "eyebrow": title if label != title else ""}
    if pics and pics[0]["area"] > 0.45:
        # PNGs are usually diagrams/screenshots (show whole); JPGs are usually photos (fill the screen)
        return {**base, "pattern": "image", "src": pics[0]["src"], "title": title, "caption": " ".join(lines)[:160],
                "fit": "contain" if pics[0]["src"].lower().endswith((".png", ".svg", ".gif")) else "cover"}
    items = grouped(body)
    if pics and len(items) >= 3:
        # picture plus a lot of text: bullets carry the text, the picture is noted for a split or a second scene
        return {**base, "pattern": "bullets", "title": title, "items": items[:6], "reveal": "one-by-one" if len(items) >= 3 else "together",
                "cues": [""] * (min(6, len(items)) - 1), "picture": pics[0]["src"]}
    if pics and (lines or title):
        flat = [i if isinstance(i, str) else i["text"] + (": " + i["detail"] if i.get("detail") else "") for i in items]
        return {**base, "pattern": "split", "src": pics[0]["src"], "title": title, "items": flat[:5] if len(flat) > 1 else None, "text": flat[0] if len(flat) == 1 else None}
    if len(lines) >= 2:
        return {**base, "pattern": "bullets", "title": title, "items": items[:7], "reveal": "together"}
    if lines and (lines[0].startswith(("“", '"')) or "—" in " ".join(lines)):
        return {**base, "pattern": "quote", "text": lines[0].strip("“”\""), "who": lines[1].lstrip("—- ") if len(lines) > 1 else ""}
    return {**base, "pattern": "statement", "text": (lines[0] if lines else title), "eyebrow": title if lines else ""}


def clean(step):
    return {k: v for k, v in step.items() if v not in (None, "", [])} | {"cue": step.get("cue", ""), "notes": step.get("notes", "")}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pptx"); ap.add_argument("--install", action="store_true"); a = ap.parse_args()
    prs = Presentation(a.pptx); deck = re.sub(r"[^A-Za-z0-9_-]+", "-", os.path.splitext(os.path.basename(a.pptx))[0]).strip("-") or "deck"
    out_dir = os.path.join(KIT, "talk", "import", deck); img_dir = os.path.join(KIT, "talk", "media", "images", deck)
    os.makedirs(out_dir, exist_ok=True); os.makedirs(img_dir, exist_ok=True)
    sw, sh = prs.slide_width or Emu(12192000), prs.slide_height or Emu(6858000)
    slides = [slide_info(s, i + 1, img_dir, f"media/images/{deck}", sw, sh) for i, s in enumerate(prs.slides)]
    # the same picture on 3+ slides is branding (a logo, a frame), not content: keep it in slides.json but flag it
    from collections import Counter
    seen = Counter(p["hash"] for sl in slides for p in sl["pictures"])
    for sl in slides:
        for p in sl["pictures"]: p["repeated"] = seen[p["hash"]] >= 3
    for sl in slides: sl["content_pictures"] = [p for p in sl["pictures"] if not p["repeated"]]
    json.dump({"source": os.path.basename(a.pptx), "slides": slides}, open(os.path.join(out_dir, "slides.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    act, acts, steps = 1, ["Opening"], []
    for n, info in enumerate(slides):
        if "section" in info["layout"].lower() and steps: act += 1
        st = guess_step(info, act)
        if st["pattern"] == "act": acts.append(st.get("title") or f"Act {act}")
        closing = re.search(r"thank|question|q\s*&\s*a", (info["title"] + " " + " ".join(b["text"] for b in info["body"][:3])).lower())
        if n == len(slides) - 1 and n > 0 and (closing or (st["pattern"] in ("statement", "title") and len(info["body"]) <= 2)) and not info.get("content_pictures"):
            lines = [b["text"] for b in info["body"]]
            ask = next((l for l in lines if re.search(r"question|q\s*&\s*a", l.lower())), "")
            st = {k: v for k, v in st.items() if k not in ("text", "eyebrow", "items", "reveal", "subtitle")}
            st.update({"pattern": "end", "title": info["title"] or "Thank you", "ask": ask, "subtitle": " · ".join(l for l in lines if l != ask)[:220]})
        steps.append(clean(st))
    first = slides[0] if slides else {"title": "", "subtitle": ""}
    talk = {"title": first["title"] or deck, "subtitle": first["subtitle"], "speaker": "", "target_minutes": max(5, round(len(slides) * 1.2)),
            "acts": acts, "vocabulary": [], "music": {"src": "", "volume": 0.1}, "hud": True, "subtitles": True,
            "characters": {}, "custom_scenes": [], "steps": steps}
    if len(talk["acts"]) < act: talk["acts"] += [f"Act {k}" for k in range(len(talk["acts"]) + 1, act + 1)]
    draft = os.path.join(out_dir, "talk.draft.json")
    json.dump(talk, open(draft, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    counts = {}
    for s in steps: counts[s["pattern"]] = counts.get(s["pattern"], 0) + 1
    print(f"Read {len(slides)} slides from {os.path.basename(a.pptx)}: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    print(f"  everything found: {os.path.relpath(os.path.join(out_dir, 'slides.json'), KIT)}")
    print(f"  draft talk:       {os.path.relpath(draft, KIT)}   ({sum(len(s['pictures']) for s in slides)} pictures saved to {os.path.relpath(img_dir, KIT)})")
    if a.install:
        cur = os.path.join(KIT, "talk", "talk.json")
        if os.path.exists(cur): shutil.copy(cur, cur + ".bak")
        shutil.copy(draft, cur); print("  installed as talk/talk.json (previous one saved as talk.json.bak)")


if __name__ == "__main__":
    main()
