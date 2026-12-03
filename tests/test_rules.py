import re

import pytest

import ganda_grammar as gg

# Every rule's description carries examples ("before → after"); each one is a test of that rule.
EXAMPLES = [(rule, before.strip(), after.strip())
            for rule, (*_, description, _) in gg.RULES.items()
            for before, after in re.findall(r"([^:,;]+?) → ([^,;(]+)", description.split(": ", 1)[1])]


def test_every_rule_has_an_example_and_a_source():
    assert {rule for rule, _, _ in EXAMPLES} == set(gg.RULES)
    assert all(r.source for r in gg.RULES.values())


def test_every_rule_has_a_name_category_and_severity():
    for r in gg.RULES.values():
        assert r.name and r.category in {"spelling", "grammar", "punctuation", "spacing"}
        assert r.severity in {"error", "warning"}


@pytest.mark.parametrize("rule, before, after", EXAMPLES, ids=[f"{r}:{b}" for r, b, _ in EXAMPLES])
def test_rule_example(rule, before, after):
    r = gg.correct(before)
    assert r.text == after
    assert [e.rule for e in r.edits] == [rule]


@pytest.mark.parametrize("before, after", [
    ("Abantu bangi na abantu abalala.", "Abantu bangi n'abantu abalala."),
    ("Yagenda mukibuga. Ebitabo kyange biri wano.", "Yagenda mu kibuga. Ebitabo byange biri wano."),
    ("Twagenda na bo.", "Twagenda nabo."),
])
def test_sentences(before, after):
    assert gg.correct(before).text == after


@pytest.mark.parametrize("text", [
    "",
    "The quick brown fox jumps over the lazy dog.",
    "Abantu bangi n'abantu abalala.",  # already right
    "Ogula wa emmere?",  # wa, "where?", is not elided
    "obulamu bwe obulungi",  # bwe is a possessive here, never elided
    "Twagenda e Kampala ne Entebbe.",
    "y'ekibuga ebirungi",  # after an apostrophe the adjective may belong to an earlier noun
    "Ali mu ekyo.",  # demonstratives keep their vowel after mu and ku (§1.3(d): mu ebyo, ku olwo)
    "Tebalina ekitabo kye baagula.",  # NEG_IV: the object doesn't end the clause, so it may keep its augment
    "Yagamba 'genda' oba.",  # an apostrophe after a vowel-final word is a quote, not elision
    "Yasoma ku college.",  # ORTH_DOUBLE: colege is not a known Luganda word
])
def test_left_alone(text):
    assert gg.correct(text).edits == []


def test_edits_point_into_the_original():
    text = "Na abantu bagenda mukibuga. Ebitabo kyange biri wano, ebilala tebiriiwo."
    r = gg.correct(text)
    assert r.edits and all(text[e.start:e.end] == e.before for e in r.edits)
    assert all(a.end <= b.start for a, b in zip(r.edits, r.edits[1:]))


def test_utf16_offsets_count_emoji_twice():
    text = "😀 Na abantu bagenda mukibuga."
    chars, utf16 = gg.correct(text).edits, gg.correct(text, offsets="utf16").edits
    assert utf16 and all((u.start, u.end) == (c.start + 1, c.end + 1) for c, u in zip(chars, utf16))
    assert gg.correct("Na abantu.", offsets="utf16").edits == gg.correct("Na abantu.").edits
    with pytest.raises(ValueError):
        gg.correct(text, offsets="bytes")


def test_long_text_is_corrected_like_its_sentences():
    para = "Na abantu bagenda mukibuga. Ebitabo kyange biri wano! Nebagenda na bo? "
    one = gg.correct(para)
    whole = gg.correct(para * 500)
    assert whole.text == one.text * 500
    assert len(whole.edits) == 500 * len(one.edits)
