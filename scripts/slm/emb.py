"""MiniLM (all-MiniLM-L6-v2, int8 ONNX) sentence embeddings with a small hand-written BERT WordPiece tokenizer.
The same tokenizer is mirrored in app/slm.js so the browser and Python agree."""
import re, unicodedata, onnxruntime as ort, numpy as np
VOCAB = {w.rstrip("\n"): i for i, w in enumerate(open("/home/claude/payroll-intent-poc/app/slm/vocab.txt", encoding="utf-8"))}
CLS, SEP, UNK = VOCAB["[CLS]"], VOCAB["[SEP]"], VOCAB["[UNK]"]
def basic(t):
    t = unicodedata.normalize("NFD", t.lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+|[^\sa-z0-9]", t)
def wordpiece(w):
    if len(w) > 100: return [UNK]
    out, i = [], 0
    while i < len(w):
        j, cur = len(w), None
        while j > i:
            sub = w[i:j] if i == 0 else "##" + w[i:j]
            if sub in VOCAB: cur = VOCAB[sub]; break
            j -= 1
        if cur is None: return [UNK]
        out.append(cur); i = j
    return out
def ids_of(t): return [CLS] + [x for w in basic(t) for x in wordpiece(w)][:126] + [SEP]
S = ort.InferenceSession("/home/claude/payroll-intent-poc/app/slm/minilm-int8.onnx"); NAMES = [i.name for i in S.get_inputs()]
def emb(texts, bs=64):
    out = []
    for k in range(0, len(texts), bs):
        enc = [ids_of(t) for t in texts[k:k + bs]]; L = max(len(e) for e in enc)
        ids = np.array([e + [0] * (L - len(e)) for e in enc], dtype=np.int64); m = np.array([[1] * len(e) + [0] * (L - len(e)) for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": m, "token_type_ids": np.zeros_like(ids)}
        h = S.run(None, {n: feed[n] for n in NAMES})[0]
        v = (h * m[..., None]).sum(1) / m.sum(1, keepdims=True); out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.vstack(out)
