"""Scam X-ray: cut a message into pieces and say which warning sign each highlighted piece belongs to."""
import re


def _word_spans(text, words):
    for w in words:
        w = w.strip()
        if not w:
            continue
        lead = r"\b" if w[0].isascii() and w[0].isalnum() else ""
        for m in re.finditer(lead + re.escape(w), text, re.I):
            end = m.end()
            while end < len(text) and text[end].isascii() and text[end].isalpha():   # finish the word: block -> blocked
                end += 1
            yield m.start(), end


def xray(text, signals, rules):
    """[{"t": piece, "s": signal or None}, ...]. `rules` maps a signal to ("words", [...]) / ("regex", [...]) / ("exact", [...])."""
    spans = []
    for sig in signals:
        for how, what in rules.get(sig, ()):
            if how == "words":
                spans += [(a, b, sig) for a, b in _word_spans(text, what)]
            elif how == "regex":
                spans += [(m.start(), m.end(), sig) for rx in what for m in rx.finditer(text)]
            else:
                for piece in what:
                    spans += [(m.start(), m.end(), sig) for m in re.finditer(re.escape(piece), text)]
    chosen, last = [], 0
    for a, b, sig in sorted(spans, key=lambda x: (x[0], -(x[1] - x[0]))):
        if a >= last and b > a:
            chosen.append((a, b, sig))
            last = b
    out, last = [], 0
    for a, b, sig in chosen:
        if a > last:
            out.append({"t": text[last:a], "s": None})
        out.append({"t": text[a:b], "s": sig})
        last = b
    if last < len(text):
        out.append({"t": text[last:], "s": None})
    return out
