import sys, json, re, subprocess, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/payroll-intent-poc/scripts/slm"); sys.path.insert(0, "/home/claude/payroll-intent-poc/eval")
from normalize import Normalizer; from emb import emb
from eval_phrasings import NEED, OFF_TOPIC
from sklearn.linear_model import LogisticRegression
rng = np.random.default_rng(5)
D = "/home/claude/payroll-intent-poc/data/"
q = pd.read_csv(D + "query_phrasings.csv"); o = pd.read_csv(D + "other_phrasings.csv")
dom = json.load(open("/home/claude/payroll-intent-poc/scripts/slm/dom.json"))["dom"]
gen = [w.rstrip("\n") for w in open("/home/claude/payroll-intent-poc/app/slm/vocab.txt", encoding="utf-8")]
gen = [w for w in gen if w.isalpha() and len(w) >= 2]
N = Normalizer(dom, gen)

def noisy(text):     # same light noise as the notebook
    w = text.split(); r = rng.random()
    if r < 0.25 and len(w) > 3: w.pop(rng.integers(len(w)))
    elif r < 0.5:
        i = rng.integers(len(w)); t = w[i]
        if len(t) > 4: j = rng.integers(1, len(t) - 1); w[i] = t[:j] + t[j + 1:]
    elif r < 0.6: w = ["help"] + w
    return " ".join(w)
def heavy(text):     # free-play typing: doubled letters, swapped vowels, glued junk, missing spaces
    w = text.split()
    for _ in range(2):
        i = rng.integers(len(w)); t = w[i]; r = rng.random()
        if len(t) < 3: continue
        if r < 0.3: j = rng.integers(len(t)); w[i] = t[:j] + t[j] * 2 + t[j:]
        elif r < 0.55: w[i] = re.sub("[aeiou]", lambda m: "aeiou"[rng.integers(5)], t, count=1)
        elif r < 0.75: j = rng.integers(len(t) - 1); w[i] = t[:j] + t[j + 1] + t[j] + t[j + 2:]
        else: w[i] = t[:-1] if len(t) > 4 else t
    if rng.random() < 0.25: w[0] = "".join(rng.choice(list("qwrtpsdfghjklzxcvbnm"), int(rng.integers(5, 14)))) + w[0]
    return " ".join(w)

tr = pd.concat([q[q.split == "train"][["text", "intent"]], o[o.split == "train"][["text", "intent"]]])
tr_in, tr_o = tr[tr.intent != "other"], tr[tr.intent == "other"]
train = pd.concat([tr] + [tr_in.assign(text=tr_in.text.map(noisy)) for _ in range(4)] + [tr_in.assign(text=tr_in.text.map(heavy)) for _ in range(2)]
                  + [tr_o.assign(text=tr_o.text.map(noisy))])
te_q = q[q.split == "test"][["text", "intent"]]; te_o = o[o.split == "test"][["text", "intent"]]
ev_need = pd.DataFrame([(t, k) for k, v in NEED.items() for t in v], columns=["text", "intent"])
ev_off = pd.DataFrame([(t, "other") for t in OFF_TOPIC], columns=["text", "intent"])
user = pd.DataFrame([("Wwwhere is my seleryy", "pay_change_explain"), ("gnfdhjkvnkasvcnwsawhere is money?", "pay_change_explain"), ("salaryy where sept?", "pay_change_explain"),
                     ("where is money?", "pay_change_explain"), ("fvsdeesaaeadd dependent", "dependent_change"), ("check wrong", "pay_change_explain")], columns=["text", "intent"])
SETS = {
    "Held-out phrasings": te_q, "Held-out phrasings, typos": te_q.assign(text=te_q.text.map(heavy)),
    "Evaluation phrasings (separate voice)": ev_need, "Evaluation phrasings, heavy typos": pd.concat([ev_need.assign(text=ev_need.text.map(heavy)) for _ in range(3)]),
    "Off-topic, held out": pd.concat([te_o, ev_off]), "Off-topic, heavy typos": pd.concat([te_o, ev_off]).assign(text=lambda d: d.text.map(heavy)),
}
# normalize everything once
allt = sorted(set(train.text) | {t for s in SETS.values() for t in s.text} | set(user.text))
norm = {t: N(t) for t in allt}
texts = sorted(set(allt) | set(norm.values()))
json.dump(texts, open("/tmp/slm_texts.json", "w"))
subprocess.run(["node", "/home/claude/payroll-intent-poc/scripts/slm/tfidf_probs.js", "/tmp/slm_texts.json", "/tmp/slm_tfidf.json"], check=True)
T = json.load(open("/tmp/slm_tfidf.json")); CL = T["classes"]; TF = dict(zip(texts, np.array(T["p"])))
E = dict(zip(texts, emb(texts)))
X = np.array([E[norm[t]] for t in train.text]); y = train.intent.values
best = None
for C in [2]:   # gentle C: the browser int8 math differs slightly from Python
    head = LogisticRegression(C=C, max_iter=4000).fit(X, y)
    acc = (head.predict(np.array([E[norm[t]] for t in te_q.text])) == te_q.intent.values).mean()
    print(f"C={C}: held-out top-1 {acc:.0%}")
    if not best or acc > best[0]: best = (acc, C, head)
head = best[2]; HC = list(head.classes_); assert sorted(HC) == sorted(CL)
order = [HC.index(c) for c in CL]
def probs(texts_, mode):
    out = []
    for t in texts_:
        n = norm[t]
        if mode == "TF-IDF (today)": p = TF[t]
        elif mode == "TF-IDF + cleanup": p = TF[n]
        elif mode == "MiniLM + cleanup": p = head.predict_proba([E[n]])[0][order]
        else:   # exactly what the app does (blendText in index.html)
            h = head.predict_proba([E[n]])[0][order]; a = TF[n]; po = 0.75 * h[oi] + 0.25 * a[oi]
            mix = 0.5 * a + 0.5 * h; pn = np.delete(mix, oi); pn = pn / pn.sum() * (1 - po)
            p = np.insert(pn, oi, po)
        out.append(p)
    return np.array(out)
oi = CL.index("other")
DOMOF = {r.intent: r.domain for r in q.itertuples()}
NEEDS = [c for c in CL if c != "other"]
def gate(P):   # the app's rule: out of scope if other >= 0.5, or no single need >= 0.2 and no topic >= 0.25
    pn = np.delete(P, oi, axis=1)
    dom = np.array([[sum(r[j] for j, c in enumerate(NEEDS) if DOMOF[c] == d) for d in set(DOMOF.values())] for r in pn]).max(1)
    return (P[:, oi] >= 0.5) | ((pn.max(1) < 0.2) & (dom < 0.25))
rows = []
MODES = ["TF-IDF (today)", "TF-IDF + cleanup", "MiniLM + cleanup", "MiniLM + TF-IDF + cleanup"]
for name, s in SETS.items():
    for m in MODES:
        P = probs(s.text, m); g = gate(P)
        if name.startswith("Off-topic"):
            rows.append((name, m, f"{g.mean():.0%} caught"))
        else:
            pn = np.delete(P, oi, axis=1); cn = [c for c in CL if c != "other"]
            top = np.array(cn)[pn.argmax(1)]; top3 = np.argsort(-pn, 1)[:, :3]
            t3 = np.mean([s.intent.values[i] in [cn[j] for j in top3[i]] for i in range(len(s))])
            rows.append((name, m, f"{(top == s.intent.values).mean():.0%} right · top 3 {t3:.0%} · wrongly off-topic {g.mean():.0%}"))
R = pd.DataFrame(rows, columns=["test set", "approach", "result"])
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
print(R.pivot(index="test set", columns="approach", values="result")[MODES].to_string())
print()
for m in MODES:
    P = probs(user.text, m); pn = np.delete(P, oi, axis=1); cn = [c for c in CL if c != "other"]; g = gate(P)
    print(m.ljust(28), [f"{t[:22]}→{cn[pn[i].argmax()]}{'' if not g[i] else ' (OFF)'} {pn[i].max():.2f}" for i, t in enumerate(user.text)])
import pickle; pickle.dump(dict(head=head, CL=CL, C=best[1]), open("/tmp/slm_head.pkl", "wb"))

# ---- final head for the app: all phrasings (the separate evaluation phrasings stay out), same recipe ----
alltr = pd.concat([q[["text", "intent"]], o[["text", "intent"]]])
a_in, a_o = alltr[alltr.intent != "other"], alltr[alltr.intent == "other"]
final = pd.concat([alltr] + [a_in.assign(text=a_in.text.map(noisy)) for _ in range(4)] + [a_in.assign(text=a_in.text.map(heavy)) for _ in range(2)] + [a_o.assign(text=a_o.text.map(noisy))])
ft = sorted(set(final.text)); fn = {t: N(t) for t in ft}; need = sorted(set(fn.values()) - set(E))
E.update(dict(zip(need, emb(need)))) if need else None
# the gentlest C that scored as well: the browser's int8 math differs slightly from Python's
fh = LogisticRegression(C=2, max_iter=4000).fit(np.array([E[fn[t]] for t in final.text]), final.intent.values)
FC = list(fh.classes_); o2 = [FC.index(c) for c in CL]
json.dump({"model": "all-MiniLM-L6-v2 (int8 ONNX), mean pooling, L2 normalised", "classes": CL, "coef": np.round(fh.coef_[o2], 5).tolist(),
           "intercept": np.round(fh.intercept_[o2], 5).tolist(), "blend": 0.5, "dom": dom,
           "parity": {"texts": ["where is my salary", "i got married", "is the cafeteria open"], "emb": np.round(emb(["where is my salary", "i got married", "is the cafeteria open"])[:, :8], 5).tolist()}},
          open("/home/claude/payroll-intent-poc/app/slm/head.json", "w"))
print("wrote head", np.array(fh.coef_).shape)
