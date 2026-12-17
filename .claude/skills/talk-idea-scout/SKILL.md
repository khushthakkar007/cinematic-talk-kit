---
name: talk-idea-scout
description: Research step for cinematic-talk-kit talks - finds what other speakers, keynotes, title designers and web/motion designers have done for moments like the ones in this talk, and writes a reference board that the motion menu turns into options. Use after import and before the storyboard, or when a single scene needs fresh ideas.
---

# Idea scout: research before ideas

Good motion ideas come from looking at what already works. Before proposing animations, spend a few minutes finding real
examples for the *moments* in this talk, then hand a short reference board to `talk-motion-menu`.
Kit: https://github.com/khushthakkar007/cinematic-talk-kit

## 1. Find the moments (from the deck or storyboard)

List the 6–12 moments that matter, each with a **type** (this is what you search for, not the topic):

| Type | Examples of the moment |
|---|---|
| hook / opening | a title reveal, a question, a striking image |
| problem / threat | something scary, broken, slow, expensive |
| impact / energy | loud, fast, powerful, a big change |
| missing / question | "what's wrong with this picture?", a gap |
| memory / first impression | a moment captured, "you never forget…" |
| contrast / myth | X not Y, before → after, old vs new |
| the turn / the idea | the emotional pivot, "what if…" |
| journey / process | steps, a pipeline, how it works, movement |
| number / result | a stat, a chart, an improvement |
| object / product / prototype | a photo of the thing they built |
| close / thanks / handover | the last line, Q&A |

## 2. Search (6–12 searches, sent together)

Search by moment type + format, and once or twice by the talk's own field. Recipes:

- `keynote opening title reveal animation`, `product reveal keynote motion design`, `TED talk opening visuals`
- `motion design <type> transition`, `title sequence <mood> typography` (Art of the Title is good for type and mood)
- `GSAP <effect> codepen` / `codrops <effect>` (web techniques you can rebuild), `three.js <effect> example`
- `data reveal animation stat counter keynote`, `before after reveal animation`, `process diagram animation explainer`
- Field: `<field> conference keynote visuals`, `<field> explainer animation` (e.g. robotics, health, finance)

Use the web search tool (standard mode first), then open 3–6 of the most promising pages to see what actually happens.
No web access in this session? Say so in one line and use the idea bank in `talk-motion-menu` instead.

## 3. Write `talk/REFERENCES.md`

For each moment: 2–4 references, each one line, plus the technique to borrow and the nearest kit tool.
```
## 3 · Meet the robot (problem / threat)
- [Title](https://…) — the room dims and the object looms closer as the narrator names the danger.  Borrow: slow push + vignette on the word.  Kit: fx vignette + creep + tremble
- [Title](https://…) — shockwave rings on each drum hit.  Borrow: one ring burst per spoken beat.  Kit: fx shockwave (part per beat)
```
Keep it scannable: the speaker may read it, the motion menu will use it.

## Rules

- **Borrow techniques, never assets.** No copying others' footage, images, music, fonts you don't have a licence for, characters,
  mascots or brand marks. Describe what they did; rebuild the idea with the kit's own effects or a custom scene.
- Cite every reference with a working link. Don't invent examples or describe a page you didn't open.
- Respect the talk's tone: a funeral-home budget review doesn't get the product-launch treatment. Note tone in the board's first line.
- Time-box it: research should take minutes, not an hour. If a moment has no good references, say so and move on.
