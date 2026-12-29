"""A text-only window onto the Halden portal for AI-agent testers.

The agent sees only what an employee would see: the page, any suggestion cards, the
assistant, and forms. It never sees the behind-the-scenes panel, scores or the log.
Each call replays the session so far from a log file, does one new thing, and prints the page.

  python portal.py <session_dir> start <E0007|E0112|E0233|E0361> <2026-09-16|2026-11-20|2026-12-18>
  python portal.py <session_dir> look
  python portal.py <session_dir> click <n>           (n from the numbered list in the last view)
  python portal.py <session_dir> search "<words>"
  python portal.py <session_dir> ask "<words>"       (opens the assistant and sends a message)
  python portal.py <session_dir> fill <n> "<words>"  (type into a numbered text box)
  python portal.py <session_dir> life <marriage|child|remove_dep|move:NJ|bank|punch|expense|overtime|bonus>
  python portal.py <session_dir> wait <1|7>          (days pass)
  python portal.py <session_dir> home
"""
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright

URL = "http://localhost:8811/app/"
COLLECT = r"""(clickLab) => {
  const vis = (el) => el && el.offsetParent !== null && getComputedStyle(el).visibility !== "hidden";
  const roots = [];
  const tm = document.getElementById("toolModal"), chat = document.getElementById("chat");
  if (tm && getComputedStyle(tm).display !== "none" && tm.classList.contains("on") || (tm && vis(tm.querySelector(".dlg")))) roots.push(["FORM", tm]);
  else { roots.push(["PAGE", document.getElementById("app")]); if (chat && vis(chat.querySelector("#chatIn"))) roots.push(["ASSISTANT", chat]); }
  document.querySelectorAll("[data-ag]").forEach((e) => e.removeAttribute("data-ag"));
  let n = 0; const items = []; const out = [];
  for (const [name, root] of roots) {
    out.push(`=== ${name} ===`);
    out.push(root.innerText.replace(/\n{3,}/g, "\n\n").trim());
    const els = [...root.querySelectorAll("button, summary, a[href], label, input:not([type=hidden]), select, textarea")].filter(vis);
    for (const el of els) {
      if (el.tagName === "INPUT" && (el.type === "radio" || el.type === "checkbox") && el.closest("label")) continue;
      let lab = (el.getAttribute("aria-label") || el.innerText || el.placeholder || el.value || "").replace(/\s+/g, " ").trim().slice(0, 90);
      if (!lab) continue;
      const kind = ["INPUT", "TEXTAREA"].includes(el.tagName) && !["radio", "checkbox", "submit", "button"].includes(el.type) ? "text box" : (el.tagName === "SELECT" ? "dropdown" : "button");
      if (clickLab && lab === clickLab) { el.click(); return { clicked: true }; }
      n++; el.setAttribute("data-ag", n); items.push({ n, lab, kind, region: name });
    }
  }
  out.push("=== THINGS YOU CAN USE ===");
  for (const it of items) out.push(`[${it.n}] ${it.kind}: ${it.lab}`);
  return { text: out.join("\n"), items };
}"""

async def apply(pg, a, items):
    k = a["do"]
    if k == "click":
        # On replay, find the item by its label first (numbers can shift as the assistant answers)
        it = next((i for i in items if a.get("lab") and i["lab"] == a["lab"]), None) or next((i for i in items if i["n"] == a["n"]), None)
        if not it: return "No item with that number."
        a["lab"] = it["lab"]
        await pg.wait_for_timeout(300)
        r = await pg.evaluate(COLLECT, a["lab"])          # find and click by label in one step (the assistant re-renders as it answers)
        if not r.get("clicked"): return "That item is no longer on the screen."
    elif k == "fill":
        await pg.fill(f"[data-ag=\"{a['n']}\"]", a["text"])
        await pg.evaluate(f"() => document.querySelector('[data-ag=\"{a['n']}\"]').dispatchEvent(new Event('change', {{bubbles: true}}))")
    elif k == "search":
        await pg.evaluate("() => { const t = document.getElementById('toolModal'); document.getElementById('home').click(); }")
        await pg.fill("#q", a["text"]); await pg.press("#q", "Enter"); await pg.wait_for_timeout(150)
    elif k == "ask":
        if not await pg.evaluate("() => document.getElementById('chatIn').offsetParent !== null"):
            await pg.evaluate("() => document.getElementById('fab').click()"); await pg.wait_for_timeout(60)
        await pg.fill("#chatIn", a["text"]); await pg.press("#chatIn", "Enter"); await pg.wait_for_timeout(900)
    elif k == "life":
        ev, _, st = a["what"].partition(":")
        if st: await pg.evaluate(f"() => {{ document.getElementById('lifeState').value = '{st}'; }}")
        await pg.evaluate(f"() => document.querySelector('[data-life={ev}]').click()")
    elif k == "wait":
        await pg.evaluate(f"() => document.querySelector('[data-life=time][data-n=\"{a['n']}\"]').click()")
    elif k == "home":
        await pg.evaluate("() => document.getElementById('home').click()")
    await pg.wait_for_timeout(60)
    return ""

async def main():
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True); cmd = sys.argv[2]; args = sys.argv[3:]
    logf = d / "actions.json"
    log = json.loads(logf.read_text()) if logf.exists() else []
    if cmd == "start":
        log = [{"do": "start", "pid": args[0], "date": args[1]}]
    elif not log:
        print("Start a session first."); return
    new = None
    if cmd == "click": new = {"do": "click", "n": int(args[0])}
    elif cmd == "fill": new = {"do": "fill", "n": int(args[0]), "text": args[1]}
    elif cmd in ("search", "ask"): new = {"do": cmd, "text": " ".join(args)}
    elif cmd == "life": new = {"do": "life", "what": args[0]}
    elif cmd == "wait": new = {"do": "wait", "n": int(args[0])}
    elif cmd == "home": new = {"do": "home"}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        await ctx.route("**/*", lambda r: r.continue_() if "localhost" in r.request.url else r.abort())
        pg = await ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_function("() => window.__demo && document.querySelector('[data-pid]') && ['ready', 'failed'].includes(SLM.state())", timeout=60000)
        s = log[0]
        await pg.click(f"[data-pid={s['pid']}]"); await pg.click(f"[data-date='{s['date']}']"); await pg.click("#enter"); await pg.wait_for_timeout(80)
        view = await pg.evaluate(COLLECT, None)
        for a in log[1:]:
            await apply(pg, a, view["items"]); view = await pg.evaluate(COLLECT, None)
        msg = ""
        if new:
            msg = await apply(pg, new, view["items"])
            if not msg: log.append(new)
            view = await pg.evaluate(COLLECT, None)
        logf.write_text(json.dumps(log, indent=1))
        # Evaluator-only record (the agent is told not to read it)
        st = await pg.evaluate("() => ({ cards: __demo.cards(), pred: __demo.predict() })")
        with open(d / ".scores.jsonl", "a") as f:
            f.write(json.dumps({"step": len(log) - 1, "action": new or log[0], "cards": st["cards"], "top": [[n["id"], round(n["p"], 3)] for n in st["pred"]["needs"][:3]], "none": st["pred"]["pNone"]}) + "\n")
        if msg: print(msg)
        print(view["text"][:7000])
        if errs: print("\n(page errors: " + "; ".join(errs) + ")")
        await b.close()

asyncio.run(main())
