// Example custom scene: words orbiting a centre word. Use it with  "pattern": "example-orbit", "title": "…", "items": ["…", "…"]
// and add "scenes/example-orbit.js" to custom_scenes in talk.json. See .claude/skills/talk-show-engine.
registerScene("example-orbit", (step, kit) => {
  const el = document.createElement("section"); el.className = "scene";
  el.style.cssText = "place-content:center;text-align:center";
  const items = step.items || [];
  el.innerHTML = `<div style="position:relative;width:60cqw;height:60cqh;margin:auto">
      <h2 class="display" style="position:absolute;inset:0;display:grid;place-items:center;font-size:4.4cqw"><span style="max-width:30cqw">${kit.rich(step.title || "")}</span></h2>
      ${items.map((t, i) => { const a = (i / items.length) * Math.PI * 2 - Math.PI / 2;
        return `<div class="orb" style="position:absolute;left:${50 + Math.cos(a) * 42}%;top:${50 + Math.sin(a) * 40}%;transform:translate(-50%,-50%);font-size:1.8cqw;padding:1cqh 1.4cqw;border:1px solid var(--line);border-radius:99px;background:rgba(255,255,255,.04)">${kit.rich(t)}</div>`; }).join("")}
    </div>`;
  return { el, enter(tl, t) { kit.fx.halo(tl, t, el, { size: 55, opacity: 0.6 });   // effects from the library work in custom scenes too
     kit.rise(tl, el.querySelector("h2"), t, 0, 2); tl.from(el.querySelectorAll(".orb"), { scale: 0.6, autoAlpha: 0, duration: 0.8, stagger: 0.12, ease: "back.out(1.7)" }, t + 0.4); } };
});
