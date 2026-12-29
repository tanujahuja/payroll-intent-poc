// Runs the two exported models in the browser, exactly as trained in notebooks 02 and 03.
// 1. Text classifier: TF-IDF on words, word pairs and 3-4 letter chunks, then logistic regression.
// 2. Intent model: gradient-boosted trees over 87 variables.
// Works in the browser (window.Engine) and in Node (for parity tests).
(function (root) {
  "use strict";
  let TC = null, IM = null, KEEP = null;

  function load(tc, im) {
    TC = tc; IM = im;
    KEEP = new Map(tc.keep.map((col, i) => [col, i]));
  }

  // ---------- text classifier ----------
  function wordFeatures(text) {
    const toks = (text.toLowerCase().match(/[a-z0-9]+/g) || []).filter((t) => t.length >= 2 || /\d/.test(t));
    return toks;
  }
  function ngramsWord(text) {
    // sklearn's default token_pattern keeps tokens of 2+ characters; ours is [a-z0-9]+ (1+), matching the export
    const t = text.toLowerCase().match(/[a-z0-9]+/g) || [];
    const out = [...t];
    for (let i = 0; i + 1 < t.length; i++) out.push(t[i] + " " + t[i + 1]);
    return out;
  }
  function ngramsCharWb(text) {
    const doc = text.toLowerCase().replace(/\s\s+/g, " ");
    const out = [];
    for (const w0 of doc.split(/\s+/).filter(Boolean)) {
      const w = " " + w0 + " ";
      for (let n = 3; n <= 4; n++) {
        let off = 0;
        out.push(w.slice(off, off + n));
        while (off + n < w.length) { off++; out.push(w.slice(off, off + n)); }
        if (off === 0) break;
      }
    }
    return out;
  }
  function tfidf(grams, vocab, idf, offset, into) {
    const tf = new Map();
    for (const g of grams) { const j = vocab[g]; if (j !== undefined) tf.set(j, (tf.get(j) || 0) + 1); }
    let norm = 0; const vals = [];
    for (const [j, c] of tf) { const v = (1 + Math.log(c)) * idf[j]; vals.push([j, v]); norm += v * v; }
    norm = Math.sqrt(norm) || 1;
    for (const [j, v] of vals) into.push([j + offset, v / norm]);
  }
  // blend: optional { raw, w } from the small language model (same 25 classes), mixed in with weight w
  function textProba(text, blend) {
    const feats = [];
    tfidf(ngramsWord(text), TC.word.vocab, TC.word.idf, 0, feats);
    tfidf(ngramsCharWb(text), TC.char.vocab, TC.char.idf, TC.n_word, feats);
    const z = TC.intercept.slice();
    for (const [col, v] of feats) {
      const k = KEEP.get(col); if (k === undefined) continue;
      for (let c = 0; c < z.length; c++) z[c] += TC.coef[c][k] * v;
    }
    const known = feats.length;
    const m = Math.max(...z), e = z.map((x) => Math.exp(x - m)), s = e.reduce((a, b) => a + b, 0);
    let p = e.map((x) => x / s);
    if (blend && blend.raw && blend.raw.length === p.length) p = p.map((x, i) => (1 - blend.w) * x + blend.w * blend.raw[i]);
    // the "other" class (not a payroll or HR question) is split off: callers see the 24 needs only
    const oi = TC.classes.indexOf(TC.other_class || "other");
    if (oi < 0) return { classes: TC.classes, p, known, pOther: 0, inScope: true, raw: p };
    const classes = TC.classes.filter((_, i) => i !== oi), pn = p.filter((_, i) => i !== oi);
    const pOther = p[oi], top = Math.max(...pn);
    const inScope = pOther < TC.other_threshold && top >= TC.need_floor;
    return { classes, p: pn, known, pOther, inScope, raw: p };
  }

  // ---------- intent model ----------
  function intentProba(x) {
    const raw = IM.baseline.slice();
    for (const it of IM.trees) for (let k = 0; k < it.length; k++) {
      const t = it[k]; let n = 0;
      while (!t.leaf[n]) n = x[t.f[n]] <= t.t[n] ? t.l[n] : t.r[n];
      raw[k] += t.v[n];
    }
    const m = Math.max(...raw), e = raw.map((v) => Math.exp(v - m)), s = e.reduce((a, b) => a + b, 0);
    return e.map((v) => v / s);
  }
  function vector(values) { return IM.features.map((f) => Number(values[f]) || 0); }
  function predict(values) {
    const p = intentProba(vector(values));
    const ni = IM.classes.indexOf("none");
    const needs = IM.classes.map((c, i) => ({ id: c, p: p[i] })).filter((d) => d.id !== "none").sort((a, b) => b.p - a.p);
    return { pNone: p[ni], needs };
  }
  // Which inputs pushed the top need up? Set each non-zero input to 0 and re-score.
  function drivers(values, need, limit = 4) {
    const base = predict(values).needs.find((n) => n.id === need).p;
    const out = [];
    for (const f of IM.features) {
      if (!Number(values[f])) continue;
      const v2 = Object.assign({}, values, { [f]: 0 });
      const p2 = predict(v2).needs.find((n) => n.id === need).p;
      if (base - p2 > 0.01) out.push({ f, delta: base - p2 });
    }
    return out.sort((a, b) => b.delta - a.delta).slice(0, limit);
  }
  // In the moment: multiply what they typed by what their situation says, equal weight.
  function combine(textP, values) {
    const ctx = predict(values);
    const byId = Object.fromEntries(ctx.needs.map((n) => [n.id, n.p]));
    const z = textP.classes.map((c, i) => textP.p[i] * Math.pow((byId[c] || 0) + 1e-6, IM.combine_weight));
    const s = z.reduce((a, b) => a + b, 0);
    return textP.classes.map((c, i) => ({ id: c, p: z[i] / s, text: textP.p[i], ctx: byId[c] || 0 })).sort((a, b) => b.p - a.p);
  }

  const api = { load, textProba, predict, drivers, combine, vector, groups: () => IM.groups, threshold: () => IM.show_threshold, answerBar: () => TC.answer_threshold };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Engine = api;
})(typeof window !== "undefined" ? window : globalThis);
