import asyncio, base64, os, json, time, subprocess, shutil
from playwright.async_api import async_playwright

ROOT = "http://localhost:8811/app/"
FONT_CSS = "".join(f"@font-face{{font-family:'Figtree';font-style:normal;font-weight:{w};font-display:block;src:url(https://fonts.gstatic.com/figtree-{w}.woff2) format('woff2')}}" for w in (400,500,600,700))

OVERLAY = r"""
(() => {
 const css = `
 #__cur{position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transform:translate(-3px,-2px);transition:opacity .2s}
 .__rip{position:fixed;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid #2f6fe4;z-index:2147483646;pointer-events:none;animation:__r .55s ease-out forwards}
 @keyframes __r{from{transform:scale(.3);opacity:1}to{transform:scale(1.6);opacity:0}}
 #__lab{position:fixed;z-index:2147483645;pointer-events:none;background:#0f1b2d;color:#fff;font:600 21px/1.35 Figtree,sans-serif;padding:12px 18px;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.28);opacity:0;transform:translateY(8px);transition:opacity .35s,transform .35s;max-width:560px}
 #__lab.on{opacity:1;transform:none}
 #__lab small{display:block;font-weight:500;font-size:15px;color:#a9c2ff;letter-spacing:.04em;text-transform:uppercase;margin-bottom:2px}
 #__hlbox{position:fixed;z-index:2147483644;pointer-events:none;border:3px solid #ffd166;border-radius:10px;box-shadow:0 0 0 4px rgba(255,209,102,.25);opacity:0;transition:opacity .3s}
 `;
 const add = () => {
  if (document.getElementById('__cur')) return;
  const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
  const c = document.createElement('div'); c.id = '__cur';
  c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 2l17 11-7.5 1.5L17 23l-3.4 1.6-4.4-8.4L3 21z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  document.body.appendChild(c);
  const l = document.createElement('div'); l.id = '__lab'; document.body.appendChild(l);
  const hb = document.createElement('div'); hb.id = '__hlbox'; document.body.appendChild(hb);
  const loop = () => { const sel = window.__hlsel; const e = sel && document.querySelector(sel); if (e) { const r = e.getBoundingClientRect(); Object.assign(hb.style, {left: (r.left - 5) + 'px', top: (r.top - 5) + 'px', width: (r.width + 10) + 'px', height: (r.height + 10) + 'px', opacity: 1}); } else hb.style.opacity = 0; requestAnimationFrame(loop); }; loop();
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', e => { const r = document.createElement('div'); r.className = '__rip'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; document.body.appendChild(r); setTimeout(() => r.remove(), 700); }, true);
 };
 if (document.readyState === 'loading') addEventListener('DOMContentLoaded', add); else add();
 window.__label = (kicker, text, x, y) => { const l = document.getElementById('__lab'); l.innerHTML = (kicker ? '<small>' + kicker + '</small>' : '') + text; l.style.left = x + 'px'; l.style.top = y + 'px'; l.classList.add('on'); };
 window.__unlabel = () => document.getElementById('__lab').classList.remove('on');
 window.__hl = (sel) => { window.__hlsel = sel || null; };
})();
"""

class Rec:
    def __init__(self, name, w=1920, h=1080):
        self.name, self.w, self.h = name, w, h
        self.dir = f"/home/claude/rec/out/{name}_frames"; shutil.rmtree(self.dir, ignore_errors=True); os.makedirs(self.dir)
        self.frames = []; self.marks = []; self.mx, self.my = w * 0.3, h * 0.5

    async def start(self, p):
        self.b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--force-color-profile=srgb", "--hide-scrollbars"])
        self.ctx = await self.b.new_context(viewport={"width": self.w, "height": self.h}, device_scale_factor=1)
        async def route(r):
            u = r.request.url
            if "localhost" in u: return await r.continue_()
            if "fonts.googleapis.com" in u: return await r.fulfill(status=200, content_type="text/css", body=FONT_CSS)
            if "fonts.gstatic.com/figtree-" in u:
                w = u.split("figtree-")[1].split(".")[0]
                return await r.fulfill(status=200, content_type="font/woff2", body=open(f"/home/claude/rec/fonts/figtree-latin-{w}-normal.woff2", "rb").read(), headers={"access-control-allow-origin": "*"})
            return await r.abort()
        await self.ctx.route("**/*", route)
        await self.ctx.add_init_script(OVERLAY)
        self.pg = await self.ctx.new_page()
        self.errs = []; self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        await self.pg.goto(ROOT); await self.pg.wait_for_timeout(1200)
        await self.pg.evaluate("document.fonts.ready")
        await self.pg.mouse.move(self.mx, self.my)
        self.cdp = await self.ctx.new_cdp_session(self.pg)
        self.cdp.on("Page.screencastFrame", self._frame)
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": self.w, "maxHeight": self.h, "everyNthFrame": 1})
        await self.pg.wait_for_timeout(300)
        self.t0 = time.time()

    async def _frame(self, f):
        i = len(self.frames); fn = f"{self.dir}/{i:05d}.jpg"
        open(fn, "wb").write(base64.b64decode(f["data"]))
        self.frames.append((f["metadata"]["timestamp"], fn)); self.recv = getattr(self, "recv", []); self.recv.append((f["metadata"]["timestamp"], time.time()))
        try: await self.cdp.send("Page.screencastFrameAck", {"sessionId": f["sessionId"]})
        except Exception: pass

    def now(self): return time.time() - self.t0
    def mark(self, label): self.marks.append((round(self.now(), 2), label)); print(f"{self.now():6.2f}  {label}")

    async def until(self, t):
        d = t - self.now()
        if d > 0: await self.pg.wait_for_timeout(int(d * 1000))

    async def wait(self, s): await self.pg.wait_for_timeout(int(s * 1000))

    async def move_to(self, sel, dur=0.7, nth=0):
        loc = self.pg.locator(sel).nth(nth)
        await loc.scroll_into_view_if_needed()
        bb = await loc.bounding_box()
        x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        t0 = time.time(); sx, sy = self.mx, self.my
        while True:
            t = min(1.0, (time.time() - t0) / dur); e = t * t * (3 - 2 * t)
            await self.pg.mouse.move(sx + (x - sx) * e, sy + (y - sy) * e)
            if t >= 1: break
            await asyncio.sleep(0.025)
        self.mx, self.my = x, y

    async def click(self, sel, dur=0.7, nth=0, after=0.35):
        await self.move_to(sel, dur, nth)
        await self.wait(0.12)
        await self.pg.mouse.down(); await self.wait(0.07); await self.pg.mouse.up()
        await self.wait(after)

    async def type(self, sel, text, delay=55):
        await self.click(sel)
        await self.pg.keyboard.type(text, delay=delay)

    async def type_words(self, sel, text, gap=0.11):
        await self.click(sel)
        for ch in text:
            await self.pg.keyboard.insert_text(ch)
            await asyncio.sleep(gap / 3)

    async def label(self, kicker, text, x=None, y=None):
        if x is None: x = 40
        if y is None: y = self.h - 150
        await self.pg.evaluate("([k,t,x,y]) => __label(k,t,x,y)", [kicker, text, x, y])

    async def unlabel(self): await self.pg.evaluate("__unlabel()")
    async def hl(self, sel=None): await self.pg.evaluate("s => __hl(s)", sel)

    async def shot(self, name):
        os.makedirs("/home/claude/rec/out/shots", exist_ok=True)
        await self.pg.screenshot(path=f"/home/claude/rec/out/shots/{name}.png")

    async def stop(self):
        await self.wait(0.3)
        self.t_end = self.now()
        await self.cdp.send("Page.stopScreencast"); await self.wait(0.3)
        await self.b.close()
        return self.encode()

    def encode(self, fps=30):
        fr = sorted(self.frames); T0 = self.t0
        before = [f for f in fr if f[0] <= T0]
        fr = ([(T0, before[-1][1])] if before else []) + [f for f in fr if f[0] > T0]
        end = T0 + self.t_end
        fr = [f for f in fr if f[0] < end]
        lines = []
        for (t, fn), (t2, _) in zip(fr, fr[1:] + [(end, None)]):
            lines.append(f"file '{fn}'\nduration {max(t2 - t, 0.001):.4f}")
        lines.append(f"file '{fr[-1][1]}'")
        open(f"{self.dir}/list.txt", "w").write("\n".join(lines))
        out = f"/home/claude/rec/out/{self.name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{self.dir}/list.txt",
                        "-vf", f"fps={fps},scale={self.w}:{self.h}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", out], check=True)
        return out
