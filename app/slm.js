// Small language model for reading what people type: all-MiniLM-L6-v2 (int8 ONNX, 23 MB), run on this device
// with onnxruntime-web. A classifier head trained on Halden's phrasings sits on top of its sentence embeddings,
// and is blended with the letter-and-word model in engine.js. A spelling cleanup runs first, so
// "Wwwhere is my seleryy" is read as "where is my salary". Mirrors /home/claude/slm/{normalize,emb}.py.
window.SLM = (() => {
  let session = null, head = null, vocab = null, dom = null, gen = null, domByLen = [], state = "off", err = "";
  const cache = new Map();

  // ---------- spelling cleanup ----------
  function known(w) { return dom.has(w) || gen.has(w) || /^\d+$/.test(w); }
  function dl(a, b, cap) {
    if (Math.abs(a.length - b.length) > cap) return cap + 1;
    let prev2 = null, prev = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i]; let best = i;
      for (let j = 1; j <= b.length; j++) {
        const c = a[i - 1] === b[j - 1] ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + c);
        if (prev2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
        best = Math.min(best, cur[j]);
      }
      if (best > cap) return cap + 1;
      prev2 = prev; prev = cur;
    }
    return prev[b.length];
  }
  const skel = (w) => w.replace(/[aeiou]/g, "").replace(/(.)\1+/g, "$1");
  function fix(w) {
    if (known(w)) return w;
    if (/[bcdfghjklmnpqrstvwxz]{5,}/.test(w) || (w.length >= 10 && /[bcdfghjklmnpqrstvwxz]{4,}/.test(w) && !/(where|what|when|pay|tax)/.test(w))) {
      for (let k = 1; k < w.length - 3; k++) if (dom.has(w.slice(k))) return w.slice(k);   // mash glued onto a word
      return "";                                                                          // keyboard mash
    }
    const c = w.replace(/(.)\1+/g, "$1");
    if (dom.has(c)) return c;
    // vowels are where most typos happen: "selereyy" and "salary" share the skeleton "slry"
    const sk = skel(w);
    if (sk.length >= 3) {
      let best = null, bd = 99;
      for (const d of domByLen) { if (d.length >= 4 && skel(d) === sk) { const x = dl(c, d, 9); if (x < bd) { best = d; bd = x; } } }
      if (best && bd <= Math.max(2, Math.ceil(w.length / 2))) return best;
    }
    for (const cand of [w, c]) {
      const cap = cand.length <= 4 ? 1 : cand.length <= 8 ? 2 : 3;
      let best = null, bd = cap + 1;
      for (const d of domByLen) {
        if (Math.abs(d.length - cand.length) > cap || d.length < 3) continue;
        const x = dl(cand, d, cap);
        if (x < bd || (x === bd && best && d.length > best.length)) { best = d; bd = x; }
      }
      if (best) return best;
    }
    if (known(c)) return c;
    if (w.length >= 8) {
      for (let k = w.length - 3; k > 0; k--) {
        const tail = w.slice(k), hd = w.slice(0, w.length - k);
        if (tail.length >= 4 && dom.has(tail)) return tail;
        if (hd.length >= 4 && dom.has(hd)) return hd;
      }
      return /[aeiouy]/.test(w) && w.length < 14 ? w : "";   // keep a real-looking word; drop keyboard mash
    }
    return w;
  }
  function normalize(text) {
    if (!dom) return text;
    const ws = (text.toLowerCase().match(/[a-z0-9]+/g) || []).map((w) => fix(w.replace(/(.)\1\1+/g, "$1")));
    return ws.filter(Boolean).join(" ");
  }

  // ---------- BERT WordPiece tokenizer ----------
  function basic(t) {
    t = t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    return t.match(/[a-z0-9]+|[^\sa-z0-9]/g) || [];
  }
  function wordpiece(w) {
    if (w.length > 100) return [vocab.get("[UNK]")];
    const out = []; let i = 0;
    while (i < w.length) {
      let j = w.length, cur = null;
      while (j > i) { const sub = (i === 0 ? "" : "##") + w.slice(i, j); if (vocab.has(sub)) { cur = vocab.get(sub); break; } j--; }
      if (cur === null) return [vocab.get("[UNK]")];
      out.push(cur); i = j;
    }
    return out;
  }
  const idsOf = (t) => [vocab.get("[CLS]"), ...basic(t).flatMap(wordpiece).slice(0, 126), vocab.get("[SEP]")];

  // ---------- model ----------
  async function embed(text) {
    const ids = idsOf(text), L = ids.length;
    const big = (a) => BigInt64Array.from(a, (x) => BigInt(x));
    const feeds = {
      input_ids: new ort.Tensor("int64", big(ids), [1, L]),
      attention_mask: new ort.Tensor("int64", big(ids.map(() => 1)), [1, L]),
      token_type_ids: new ort.Tensor("int64", big(ids.map(() => 0)), [1, L]),
    };
    const out = await session.run(feeds), h = out[session.outputNames[0]].data, D = 384;
    const v = new Float32Array(D);
    for (let t = 0; t < L; t++) for (let d = 0; d < D; d++) v[d] += h[t * D + d] / L;
    const n = Math.hypot(...v); return v.map((x) => x / n);
  }
  function headProba(v) {
    const z = head.intercept.map((b, c) => b + head.coef[c].reduce((a, w, d) => a + w * v[d], 0));
    const m = Math.max(...z), e = z.map((x) => Math.exp(x - m)), s = e.reduce((a, b) => a + b, 0);
    return e.map((x) => x / s);
  }
  async function proba(text) {
    if (state !== "ready" || !text) return null;
    if (cache.has(text)) return cache.get(text);
    const p = headProba(await embed(text)); cache.set(text, p); return p;
  }

  async function init() {
    try {
      const [h, vt] = await Promise.all([fetch("slm/head.json").then((r) => r.json()), fetch("slm/vocab.txt").then((r) => r.text())]);
      head = h; vocab = new Map(vt.split("\n").map((w, i) => [w.replace(/\r$/, ""), i]));
      dom = new Set(h.dom); domByLen = [...dom].sort((a, b) => a.length - b.length);
      gen = new Set([...vocab.keys()].filter((w) => /^[a-z]{2,}$/.test(w)));
      state = "loading"; dispatch();
      ort.env.wasm.wasmPaths = new URL("slm/", location.href).href; ort.env.wasm.numThreads = 1;
      session = await ort.InferenceSession.create("slm/minilm-int8.onnx", { executionProviders: ["wasm"] });
      state = "ready"; dispatch();
    } catch (e) { state = "failed"; err = String(e && e.message || e); dispatch(); console.warn("Language model unavailable:", e); }
  }
  function dispatch() { window.dispatchEvent(new CustomEvent("slm", { detail: { state } })); }
  return { init, normalize, proba, embed, state: () => state, error: () => err, blend: () => (head ? head.blend : 0.5), classes: () => head && head.classes, cached: (t) => cache.get(t) || null };
})();
