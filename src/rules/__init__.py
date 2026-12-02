"""Rule engine. Each family module has RULES (id → Rule) and edits(text, tokens) → [Edit]."""
from dataclasses import replace

from . import agreement, elision, joining, orthography
from .base import Edit, Result, Rule, apply, luganda_tokens, sentences

FAMILIES = (agreement, elision, joining, orthography)  # where two edits overlap, the earlier family's wins
RULES = {rid: rule for f in FAMILIES for rid, rule in f.RULES.items()}


def correct(text, offsets="chars"):
    """offsets="chars" counts characters (Python indexes); "utf16" counts UTF-16 code units, as JavaScript does."""
    if offsets not in ("chars", "utf16"):
        raise ValueError(f'offsets must be "chars" or "utf16", not {offsets!r}')
    kept = []
    for start, end in sentences(text):
        toks = luganda_tokens(text, start, end)
        found = [e for f in FAMILIES for e in f.edits(text, toks)]
        ours = []  # edits stay inside their sentence, so overlaps are only checked within it
        for e in found:
            if all(e.end <= k.start or e.start >= k.end for k in ours):
                ours.append(e)
        kept += sorted(ours, key=lambda e: e.start)
    fixed = apply(text, kept)  # apply works in characters, so offsets change only after it
    return Result(fixed, to_utf16(text, kept) if offsets == "utf16" else kept)


def to_utf16(text, edits):
    if not edits or max(map(ord, text)) <= 0xFFFF:  # without emoji and the like, the two counts agree
        return edits
    units = [0]  # units[i]: UTF-16 code units before character i
    for ch in text:
        units.append(units[-1] + (2 if ord(ch) > 0xFFFF else 1))
    return [replace(e, start=units[e.start], end=units[e.end]) for e in edits]


__all__ = ["RULES", "Edit", "Result", "Rule", "correct"]
