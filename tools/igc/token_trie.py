"""token_trie.py: the tokens that can spell a value, step by step (token channel design, 2026-11-12).

MIP steers a value it computes by allowing, at each step, only the tokens that can still spell the value's remaining text, in any
tokenization the vocabulary has; the model chooses among them (the developer's option "ii": the right path made the only one, the
model's own token choice kept). The structure is a DAG over the text's character offsets: node i is "the first i characters are
written"; an edge from i to i + len(p) for every token whose text p starts the rest at i. Nodes that cannot reach the end are pruned,
so a plan never leaves the sampler a step with no token allowed.

vocab_pieces(tokenizer) -> list[str]      the decoded text of every token id (special tokens as their own text; never spelled)
ValueDag.build(text, pieces) -> ValueDag | None
dag.allowed(node) -> list[int]; dag.step(node, token) -> int | None; dag.end; dag.to_json() -> {"edges": [[[token, node], ...]], "end"}
"""
import re

_SPECIAL = re.compile(r'^<\|.*\|>$')
_PIECES = {}


def vocab_pieces(tokenizer):
    """The text of every token id, decoded one id at a time; cached per tokenizer."""
    key = (getattr(tokenizer, 'name_or_path', ''), len(tokenizer))
    if key not in _PIECES:
        _PIECES[key] = [tokenizer.decode([i]) for i in range(len(tokenizer))]
    return _PIECES[key]


_INDEX = {}
_END = None   # the key under which a trie node keeps the ids whose text ends there


def _index(pieces):
    """A character trie of the pieces, special tokens and empty pieces left out; cached per pieces list. Walking the text from an offset
    finds every token that starts there in time of the longest token, not of the vocabulary (the first-character index cost ~36 ms a
    value line on Qwen's 248k pieces, against the shim's 50 ms wait)."""
    key = id(pieces)
    hit = _INDEX.get(key)
    if hit is not None and hit[0] is pieces:
        return hit[1]
    root = {}
    for t, p in enumerate(pieces):
        if not p or _SPECIAL.match(p):
            continue
        node = root
        for ch in p:
            node = node.setdefault(ch, {})
        node.setdefault(_END, []).append(t)
    _INDEX[key] = (pieces, root)
    return root


class ValueDag:
    def __init__(self, edges, end):
        self.edges, self.end = edges, end   # edges[node] = {token: next node}

    @classmethod
    def build(cls, text, pieces):
        if not text:
            return None
        root = _index(pieces)
        n = len(text)
        out = [dict() for _ in range(n + 1)]
        for i in range(n):
            node = root
            for j in range(i, n):
                node = node.get(text[j])
                if node is None:
                    break
                for t in node.get(_END, ()):
                    out[i][t] = j + 1
        # keep only nodes that reach the end, walking back from it
        live = [False] * (n + 1)
        live[n] = True
        for i in range(n - 1, -1, -1):
            out[i] = {t: j for t, j in out[i].items() if live[j]}
            live[i] = bool(out[i])
        if not live[0]:
            return None
        for i in range(n):
            if not live[i]:
                out[i] = {}
        return cls(out, n)

    @classmethod
    def union(cls, texts, pieces):
        """One DAG for several texts (any spelling of one value): the subset construction over their DAGs, so a token shared by two
        spellings leads to one node that goes on in both. None when no text has a tokenization. A ValueDag among `texts` is taken
        as it is (call_skeleton.close_dag: a call's close spelled by its own token alone)."""
        dags = [d for d in (t if isinstance(t, ValueDag) else cls.build(t, pieces) for t in texts) if d is not None]
        if not dags:
            return None
        start = frozenset((i, 0) for i in range(len(dags)))
        index, edges, todo = {start: 0}, [dict()], [start]
        END = -1
        ends = set()
        while todo:
            state = todo.pop()
            here = index[state]
            nxt = {}
            for i, node in state:
                for tok, j in dags[i].edges[node].items():
                    nxt.setdefault(tok, set()).add((i, j))
            for tok, targets in nxt.items():
                done = [(i, j) for i, j in targets if j == dags[i].end]
                rest = frozenset((i, j) for i, j in targets if j != dags[i].end)
                if done and not rest:
                    edges[here][tok] = END
                    ends.add((here, tok))
                    continue
                if done:   # a spelling ends where another goes on (`1` and `1/2`): the longer is kept, the shorter is its prefix
                    pass
                if rest not in index:
                    index[rest] = len(edges)
                    edges.append(dict())
                    todo.append(rest)
                edges[here][tok] = index[rest]
        end = len(edges)
        for here, tok in ends:
            edges[here][tok] = end
        return cls(edges, end)

    def allowed(self, node):
        return list(self.edges[node]) if 0 <= node < len(self.edges) else []

    def step(self, node, token):
        return self.edges[node].get(token) if 0 <= node < len(self.edges) else None

    def to_json(self):
        return dict(edges=[[[t, j] for t, j in e.items()] for e in self.edges], end=self.end)

    @classmethod
    def build_many(cls, texts, pieces):
        """One DAG for several spellings of one value (--repetend: `0.1666...`, `0.1\\overline{6}`, `0.1(6)`; a tracker's number with
        or without its space). Node 0 is the start, the other nodes are the spellings' shared prefixes (a character trie), and every
        spelling ends at the one end node, so the shim's plan format is unchanged. A spelling that extends another (`0.1` and `0.16`)
        cannot be kept beside it, since the plan ends where the shorter one does: the longer is left out. One spelling: build().
        Returns (dag, the spellings the DAG can spell), or (None, ()) when none can be spelled."""
        texts = [t for t in dict.fromkeys(texts) if t]
        texts = [t for t in texts if not any(o != t and t.startswith(o) for o in texts)]
        if not texts:
            return None, ()
        if len(texts) == 1:
            dag = cls.build(texts[0], pieces)
            return (dag, tuple(texts)) if dag is not None else (None, ())
        root = _index(pieces)
        trie, final = [{}], set()   # trie[u] = {char: v}; final: the nodes where a spelling ends
        for t in texts:
            u = 0
            for ch in t:
                nxt = trie[u].get(ch)
                if nxt is None:
                    nxt = len(trie)
                    trie.append({})
                    trie[u][ch] = nxt
                u = nxt
            final.add(u)
        end = len(trie)   # one end node: every final trie node maps to it (a final node has no children, prefixes were left out)
        edges = [dict() for _ in range(end + 1)]
        for u in range(end):
            if u in final:
                continue
            stack = [(u, root)]   # the value's trie and the pieces' trie walked together from u
            while stack:
                v, node = stack.pop()
                for ch, w in trie[v].items():
                    pn = node.get(ch)
                    if pn is None:
                        continue
                    for tok in pn.get(_END, ()):
                        edges[u][tok] = end if w in final else w
                    if w not in final:
                        stack.append((w, pn))
        live = [False] * (end + 1)   # keep only nodes that reach the end
        live[end] = True
        changed = True
        while changed:
            changed = False
            for u in range(end):
                if not live[u] and any(live[j] for j in edges[u].values()):
                    live[u] = changed = True
        if not live[0]:
            return None, ()
        for u in range(end):
            edges[u] = {t: j for t, j in edges[u].items() if live[j]} if live[u] else {}
        dag = cls(edges, end)
        kept = tuple(t for t in texts if dag.spells(t, pieces))
        return (dag, kept) if kept else (None, ())

    def spells(self, text, pieces):
        """True when some path of the DAG writes exactly `text`."""
        frontier, seen = [(0, 0)], set()   # (node, characters of text written)
        while frontier:
            node, k = frontier.pop()
            if (node, k) in seen:
                continue
            seen.add((node, k))
            for t, j in self.edges[node].items():
                p = pieces[t]
                if not text.startswith(p, k):
                    continue
                if j == self.end:
                    if k + len(p) == len(text):
                        return True
                else:
                    frontier.append((j, k + len(p)))
        return False

    def nodes_before(self, pieces, chars=' '):
        """The nodes reached from the start by tokens made only of `chars` (the value's leading spaces): a soft plan's nodes."""
        out, frontier = {0}, [0]
        while frontier:
            node = frontier.pop()
            for t, j in self.edges[node].items():
                if j != self.end and j not in out and pieces[t] and not pieces[t].strip(chars):
                    out.add(j)
                    frontier.append(j)
        return out
