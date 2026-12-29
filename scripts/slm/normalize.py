"""Spelling cleanup before any model sees the text. Mirrored exactly in app/slm.js.
1. lowercase, keep letters/digits; 2. collapse 3+ repeated letters; 3. if a word is unknown, try it with doubled
letters collapsed, then the closest known word within a small edit distance, then peel junk glued onto a known word."""
import re, json
def build_vocab(texts, extra, bert_vocab):
    dom = set()
    for t in list(texts) + list(extra):
        dom.update(re.findall(r"[a-z0-9]+", t.lower()))
    gen = {w for w in bert_vocab if w.isalpha() and len(w) >= 2 and not w.startswith("##")}
    return sorted(dom), sorted(gen)

def dl(a, b, cap):
    # Damerau-Levenshtein (optimal string alignment) with an early exit above cap
    if abs(len(a) - len(b)) > cap: return cap + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b); best = cur[0]
        for j in range(1, len(b) + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + c)
            if prev2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
            best = min(best, cur[j])
        if best > cap: return cap + 1
        prev2, prev = prev, cur
    return prev[-1]

class Normalizer:
    def __init__(self, dom, gen):
        self.dom, self.gen = set(dom), set(gen)
        self.dom_list = sorted(dom, key=len)
    def known(self, w): return w in self.dom or w in self.gen or w.isdigit()
    def fix(self, w):
        if self.known(w): return w
        c = re.sub(r"(.)\1+", r"\1", w)                      # "seleryy" -> "selery", "wwwhere" -> "where"
        if self.known(c): return c
        for cand in (w, c):
            cap = 1 if len(cand) <= 4 else 2 if len(cand) <= 8 else 3
            best, bd = None, cap + 1
            for d in self.dom_list:
                if abs(len(d) - len(cand)) > cap or len(d) < 3: continue
                x = dl(cand, d, cap)
                if x < bd or (x == bd and best and len(d) > len(best)): best, bd = d, x
            if best: return best
        if len(w) >= 8:                                        # junk glued onto a word: "gnfdhjk...where"
            for k in range(len(w) - 3, 0, -1):
                tail, head = w[k:], w[:len(w) - k]
                if len(tail) >= 4 and tail in self.dom: return tail
                if len(head) >= 4 and head in self.dom: return head
            return ""
        return w
    def __call__(self, text):
        ws = re.findall(r"[a-z0-9]+", text.lower())
        out = [self.fix(re.sub(r"(.)\1\1+", r"\1", w)) for w in ws]
        return " ".join(x for x in out if x)
