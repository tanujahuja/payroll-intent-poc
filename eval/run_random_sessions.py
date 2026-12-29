"""Random sessions against the real portal, scored against a hidden need.

Each session: a random employee and date, a random hidden need (or none), a random
"directness" (how much of what they do relates to the need), random noise, typos and
off-topic text, sometimes a life event that fits the need. The simulated employee only
clicks and types in the portal; scoring reads the cards the platform showed.

Usage: python eval/run_random_sessions.py [sessions] [seed]
Needs the app served at http://localhost:8811/app/ and Playwright with Chrome.
"""
import asyncio, json, random, sys, statistics as st
from pathlib import Path
from playwright.async_api import async_playwright
sys.path.insert(0, str(Path(__file__).parent))
from eval_phrasings import NEED, OFF_TOPIC

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
rng = random.Random(SEED)
URL = "http://localhost:8811/app/"
DOMAINS = ["pay", "tax", "benefits", "retirement", "time", "leave", "life", "onboarding"]
DOMAIN_OF = {"pay_change_explain": "pay", "pay_shift_missing": "pay", "comp_breakdown": "pay", "w4_update": "tax", "tax_forms": "tax", "multistate_tax": "tax",
             "enrollment_choice": "benefits", "benefits_eligibility": "benefits", "dependent_change": "benefits", "k401_roth_vs_trad": "retirement", "k401_change": "retirement",
             "k401_match_vesting": "retirement", "missed_punch": "time", "overtime_rules": "time", "expense_claim": "time", "pto_carryover": "leave", "unpaid_leave": "leave",
             "shift_swap": "leave", "life_marriage": "life", "life_child": "life", "life_move": "life", "onboarding_tasks": "onboarding", "direct_deposit_setup": "onboarding", "bank_change": "onboarding"}
FITS = {"dependent_change": ["marriage", "child", "remove_dep"], "life_marriage": ["marriage"], "life_child": ["child"], "life_move": ["move"], "multistate_tax": ["move"],
        "w4_update": ["marriage", "child", "bonus"], "bank_change": ["bank"], "missed_punch": ["punch"], "expense_claim": ["expense"], "overtime_rules": ["overtime"]}
STARTS = [("E0007", "2026-09-16"), ("E0007", "2026-11-20"), ("E0007", "2026-12-18"), ("E0112", "2026-09-16"), ("E0112", "2026-11-20"), ("E0112", "2026-12-18"),
          ("E0233", "2026-12-18"), ("E0361", "2026-09-16"), ("E0361", "2026-11-20"), ("E0361", "2026-12-18")]

def typo(t):
    w = t.split()
    if len(w) > 3 and rng.random() < 0.3: w.pop(rng.randrange(len(w)))
    if rng.random() < 0.3:
        i = rng.randrange(len(w))
        if len(w[i]) > 4: j = rng.randrange(1, len(w[i]) - 1); w[i] = w[i][:j] + w[i][j + 1:]
    return " ".join(w)

def plan():
    intent = "none" if rng.random() < 0.2 else rng.choice(list(NEED))
    d = rng.uniform(0.25, 0.9); n = rng.randint(4, 10); acts = []
    life = intent in FITS and rng.random() < 0.45
    if life: acts.append(("life", rng.choice(FITS[intent])))
    for _ in range(n):
        if intent != "none" and rng.random() < d:
            r = rng.random(); dom = DOMAIN_OF[intent]
            if r < 0.45: acts.append(("visit", dom))
            elif r < 0.65: acts.append(("article", intent))
            else: acts.append(("search", typo(rng.choice(NEED[intent]))))
        else:
            r = rng.random()
            if r < 0.55: acts.append(("visit", rng.choice(DOMAINS)))
            elif r < 0.75: acts.append(("article", rng.choice(list(NEED))))
            elif r < 0.92: acts.append(("search", rng.choice(OFF_TOPIC)))
            else: acts.append(("time", rng.choice([1, 7])))
    chat = intent != "none" and rng.random() < 0.3
    pid, date = rng.choice(STARTS)
    return dict(pid=pid, date=date, intent=intent, directness=round(d, 2), life_event=life, actions=acts, chat=chat)

async def snap(pg):
    return await pg.evaluate("() => { const pr = __demo.predict(); return { cards: __demo.cards(), top: pr.needs[0].id, ptop: pr.needs[0].p, none: pr.pNone, p: Object.fromEntries(pr.needs.map(n => [n.id, n.p])) }; }")

async def do(pg, a):
    kind, arg = a
    if kind == "visit":
        await pg.evaluate("() => document.getElementById('home').click()")
        await pg.evaluate(f"() => document.querySelectorAll('.tile')[{DOMAINS.index(arg)}].click()")
    elif kind == "article":
        await pg.evaluate("() => document.getElementById('home').click()")
        await pg.evaluate(f"() => document.querySelectorAll('.tile')[{DOMAINS.index(DOMAIN_OF[arg])}].click()")
        await pg.evaluate(f"() => {{ const b = document.querySelector('[data-go=article][data-arg={arg}]'); if (b) b.click(); }}")
    elif kind == "search":
        await pg.evaluate("() => document.getElementById('home').click()")
        await pg.fill("#q", arg); await pg.press("#q", "Enter"); await pg.wait_for_timeout(120)
    elif kind == "life":
        if arg == "move":
            await pg.evaluate("() => { const s = document.getElementById('lifeState'); const opts = [...s.options].map(o => o.value).filter(v => v !== s.value); s.value = opts[Math.floor(Math.random() * opts.length)]; }")
        await pg.evaluate(f"() => document.querySelector('[data-life={arg}]').click()")
    elif kind == "time":
        await pg.evaluate(f"() => document.querySelector('[data-life=time][data-n=\"{arg}\"]').click()")
    await pg.wait_for_timeout(20)

async def session(ctx, s):
    pg = await ctx.new_page()
    await pg.goto(URL); await pg.wait_for_function("() => window.__demo && document.querySelector('[data-pid]') && ['ready', 'failed'].includes(SLM.state())", timeout=60000)
    await pg.click(f"[data-pid={s['pid']}]"); await pg.click(f"[data-date='{s['date']}']"); await pg.click("#enter"); await pg.wait_for_timeout(50)
    start = await snap(pg)
    baseline = {c["k"] for c in start["cards"]}          # what their records already justified at sign-in
    steps = [dict(n=0, action="sign in", **start)]
    for i, a in enumerate(s["actions"], 1):
        before = await snap(pg); await do(pg, a); after = await snap(pg)
        steps.append(dict(n=i, action=f"{a[0]}: {a[1]}", **after, delta_top=round(after["ptop"] - before["ptop"], 4),
                          moved=round(max(abs(after["p"][k] - before["p"][k]) for k in after["p"]), 4)))
    chat_ok = None
    if s["chat"]:
        await pg.evaluate("() => document.getElementById('fab').click()"); await pg.wait_for_timeout(50)
        await pg.fill("#chatIn", typo(rng.choice(NEED[s["intent"]]))); await pg.press("#chatIn", "Enter"); await pg.wait_for_timeout(700)
        st_ = await pg.evaluate("() => __demo.state().log.slice(0, 4).map(e => e.text).join(' | ')")
        title = await pg.evaluate(f"() => window.CONTENT.articles['{s['intent']}'].title")
        chat_ok = title.lower() in st_.lower()
    await pg.close()
    return dict(s, baseline=sorted(baseline), steps=steps, chat_ok=chat_ok)

def score(r):
    I = r["intent"]; base = set(r["baseline"])
    pred_steps = [st_["n"] for st_ in r["steps"] if any(c["k"] == I and (c["src"] == "model" or c["both"]) for c in st_["cards"])]
    any_steps = [st_["n"] for st_ in r["steps"] if any(c["k"] == I for c in st_["cards"])]
    shown_model = {c["k"] for st_ in r["steps"] for c in st_["cards"] if c["src"] == "model" or c["both"]}
    wrong = sorted(k for k in shown_model if k != I and k not in base)
    off = [st_ for st_ in r["steps"] if st_["action"].startswith("search: ") and st_["action"][8:] in OFF_TOPIC]
    first = r["steps"][0]["p"]
    end = r["steps"][-1]["p"]; ranked = sorted(end, key=lambda k: -end[k])
    return dict(predicted_at=pred_steps[0] if pred_steps else None, surfaced_at=any_steps[0] if any_steps else None, wrong=wrong,
                wrong_from_records=[k for k in wrong if first.get(k, 0) >= 0.2],          # already likely from their records at sign-in
                end_rank=(ranked.index(I) + 1) if I in end else None, peak=max(st_["p"].get(I, 0) for st_ in r["steps"]) if I in end else 0,
                fits_situation=bool(r["life_event"]) or first.get(I, 0) >= 0.1,
                off_topic_moves=[st_["moved"] for st_ in off])

async def main():
    plans = [plan() for _ in range(N)]
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        await ctx.route("**/*", lambda r: r.continue_() if "localhost" in r.request.url else r.abort())
        for i, s in enumerate(plans):
            r = await session(ctx, s); r["score"] = score(r); out.append(r)
            if (i + 1) % 25 == 0: print(f"{i + 1}/{N} sessions", flush=True)
        await b.close()
    Path(__file__).parent.joinpath("results", "random_sessions.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summarise(out), indent=1))

def summarise(out):
    for r in out:
        r["score"] = score(r)
    need = [r for r in out if r["intent"] != "none"]; none = [r for r in out if r["intent"] == "none"]
    pred = [r for r in need if r["score"]["predicted_at"] is not None]; surf = [r for r in need if r["score"]["surfaced_at"] is not None]
    S = {"sessions": len(out), "with a hidden need": len(need), "just browsing": len(none),
         "need predicted by the model": f"{len(pred) / len(need):.0%}", "need surfaced by model or rule": f"{len(surf) / len(need):.0%}",
         "median actions until predicted": st.median([r["score"]["predicted_at"] for r in pred]) if pred else None,
         "need in the top 3 being watched at the end": f"{sum(1 for r in need if (r['score']['end_rank'] or 99) <= 3) / len(need):.0%}",
         "sessions with a wrong suggestion": f"{sum(1 for r in need if r['score']['wrong']) / len(need):.0%}",
         "  of which the suggestion was already likely from their records": sum(1 for r in out if r['score']['wrong'] and set(r['score']['wrong']) <= set(r['score']['wrong_from_records'])),
         "browsing sessions that stayed quiet": f"{sum(1 for r in none if not r['score']['wrong']) / max(1, len(none)):.0%}",
         "browsing sessions quiet apart from something their records already pointed to": f"{sum(1 for r in none if set(r['score']['wrong']) <= set(r['score']['wrong_from_records'])) / max(1, len(none)):.0%}",
         "off-topic searches that moved any score by over 1 point": f"{sum(1 for r in out for m in r['score']['off_topic_moves'] if m > 0.01)} of {sum(len(r['score']['off_topic_moves']) for r in out)}"}
    for lo, hi, lab in [(0, 0.45, "low directness"), (0.45, 0.7, "medium directness"), (0.7, 1, "high directness")]:
        g = [r for r in need if lo <= r["directness"] < hi]
        if g: S[f"predicted, {lab}"] = f"{sum(1 for r in g if r['score']['predicted_at'] is not None) / len(g):.0%} of {len(g)}"
    for lab, flag in [("need fits their situation", True), ("need has no support in their situation", False)]:
        g = [r for r in need if r["score"]["fits_situation"] == flag]
        if g: S[f"predicted, {lab}"] = f"{sum(1 for r in g if r['score']['predicted_at'] is not None) / len(g):.0%} of {len(g)}"
    chats = [r for r in need if r["chat_ok"] is not None]
    if chats: S["assistant answered the hidden need"] = f"{sum(r['chat_ok'] for r in chats) / len(chats):.0%} of {len(chats)}"
    by = {}
    for r in need: by.setdefault(r["intent"], []).append(r["score"]["predicted_at"] is not None)
    S["predicted, by need"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by.items(), key=lambda kv: -sum(kv[1]) / len(kv[1]))}
    return S

if __name__ == "__main__":
    asyncio.run(main())
