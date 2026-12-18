"""The matched-variant helper: each broken construction breaks the right check."""

from __future__ import annotations

import pytest

from grapevine import MatchedVariant, check_matched_inputs

SEEN = "System: choose a venue.\nYou are agent 0.\nOptions: A, B, C, D\nYour notes: A has a hall."
ANSWERS = ["A", "B", "C", "D"]


def _variants(**overrides: object) -> list[MatchedVariant]:
    out = [MatchedVariant(f"w{i}", SEEN, label=a) for i, a in enumerate(ANSWERS)]
    for key, value in overrides.items():
        i = int(key[1:])
        out[i] = value  # type: ignore[assignment]
    return out


def test_a_balanced_matched_group_earns_one_over_k() -> None:
    r = check_matched_inputs("agent 0", _variants(), ANSWERS)
    assert r.ok and r.status == "matched" and r.balanced
    assert r.accuracy_bound == 0.25
    assert r.answers == {"w0": "A", "w1": "B", "w2": "C", "w3": "D"}
    assert r.to_dict()["counts"] == {k: 0 for k in r.counts}


def test_a_one_byte_mutation_changes_the_visible_input() -> None:
    mutated = SEEN[:30] + ("X" if SEEN[30] != "X" else "Y") + SEEN[31:]
    r = check_matched_inputs("agent 0", _variants(w2=MatchedVariant("w2", mutated, label="C")), ANSWERS)
    assert r.status == "changed_visible_input" and r.accuracy_bound is None
    assert r.failure_example is not None and r.failure_example["offset"] == 30


def test_an_answer_order_change_changes_the_visible_input() -> None:
    reordered = SEEN.replace("A, B, C, D", "B, A, C, D")
    r = check_matched_inputs("agent 0", _variants(w1=MatchedVariant("w1", reordered, label="B")), ANSWERS)
    assert r.status == "changed_visible_input"


def test_a_duplicate_winner_is_unbalanced() -> None:
    r = check_matched_inputs("agent 0", _variants(w3=MatchedVariant("w3", SEEN, label="A")), ANSWERS)
    assert r.status == "unbalanced" and not r.balanced
    assert r.accuracy_bound == 0.5
    assert r.failure_example == {"status": "unbalanced", "message": r.reasons[0][1],
                                 "repeated": ["A"], "never_correct": ["D"]}


def test_an_unbalanced_group_cannot_earn_a_quarter() -> None:
    group = [MatchedVariant("w0", SEEN, label="A"), MatchedVariant("w1", SEEN, label="A"),
             MatchedVariant("w2", SEEN, label="B")]
    r = check_matched_inputs("agent 0", group, ANSWERS, require_balanced=False)
    assert r.status == "matched" and not r.balanced
    assert r.accuracy_bound == pytest.approx(2 / 3)


def test_a_missing_world_is_an_incomplete_construction() -> None:
    r = check_matched_inputs("agent 0", _variants(w1=MatchedVariant("w1", None, label="B")), ANSWERS)
    assert r.status == "incomplete_construction"


def test_a_contradictory_label_is_a_wrong_oracle() -> None:
    v = MatchedVariant("w1", SEEN, label="B", scorer=lambda a: a == "C")
    r = check_matched_inputs("agent 0", _variants(w1=v), ANSWERS)
    assert r.status == "wrong_oracle"


@pytest.mark.parametrize("scorer", [lambda a: False, lambda a: a in ("A", "B"), lambda a: 1 / 0])
def test_a_scorer_must_accept_exactly_one_answer(scorer) -> None:  # type: ignore[no-untyped-def]
    r = check_matched_inputs("agent 0", _variants(w1=MatchedVariant("w1", SEEN, scorer=scorer)), ANSWERS)
    assert r.status == "wrong_oracle"


def test_a_label_outside_the_answer_set_is_a_wrong_oracle() -> None:
    r = check_matched_inputs("agent 0", _variants(w1=MatchedVariant("w1", SEEN, label="Z")), ANSWERS)
    assert r.status == "wrong_oracle"


def test_identifiers_that_differ_in_the_visible_input_are_a_changed_input() -> None:
    r = check_matched_inputs("agent 0", [MatchedVariant("world-7", SEEN + " world-7", label="A"),
                                         MatchedVariant("world-8", SEEN + " world-8", label="B")],
                             ["A", "B"])
    assert r.status == "changed_visible_input"


def test_too_few_variants_and_bad_answer_sets() -> None:
    assert check_matched_inputs("r", [MatchedVariant("w0", SEEN, label="A")], ["A"]).status == "incomplete_construction"
    assert check_matched_inputs("r", _variants(), ["A", "A", "B"]).status == "incomplete_construction"


def test_scorers_and_bytes_work_like_labels_and_strings() -> None:
    group = [MatchedVariant(f"w{i}", SEEN.encode(), scorer=(lambda a, g=g: a == g))
             for i, g in enumerate(ANSWERS)]
    assert check_matched_inputs("agent 0", group, ANSWERS).accuracy_bound == 0.25


def test_the_bound_covers_declared_answers_only() -> None:
    """A scorer that credits an undeclared answer voids the bound; documented, not detected."""
    seen = "Options: A, B, C\nNotes: nothing decisive."
    r = check_matched_inputs("agent 0", [
        MatchedVariant("w1", seen, scorer=lambda a: a in ("A", "C")),
        MatchedVariant("w2", seen, scorer=lambda a: a in ("B", "C")),
    ], ["A", "B"])
    assert r.status == "matched" and r.accuracy_bound == 0.5
    import grapevine.matched as m
    assert "inside ``answer_set`` only" in (m.__doc__ or "")


def test_a_variant_id_in_identical_text_is_not_a_leak() -> None:
    seen = "Options: A, B\nVariants are labelled A and B."
    r = check_matched_inputs("agent 0", [MatchedVariant("A", seen, label="A"),
                                         MatchedVariant("B", seen, label="B")], ["A", "B"])
    assert r.status == "matched"


def test_malformed_inputs_are_reported_not_coerced() -> None:
    seen = "Options: A, B"
    good = [MatchedVariant("w1", seen, label="A"), MatchedVariant("w2", seen, label="B")]
    assert check_matched_inputs("r", good, "AB").status == "incomplete_construction"
    assert check_matched_inputs("r", [MatchedVariant("w1", 3, label="A"),  # type: ignore[arg-type]
                                      MatchedVariant("w2", 3, label="B")],  # type: ignore[arg-type]
                                ["A", "B"]).status == "incomplete_construction"
    assert check_matched_inputs("r", [MatchedVariant(1, seen, label="A"),  # type: ignore[arg-type]
                                      MatchedVariant(2, seen, label="B")],  # type: ignore[arg-type]
                                ["A", "B"]).status == "incomplete_construction"
    assert check_matched_inputs("r", [MatchedVariant("w1", "\ud800", label="A"),
                                      MatchedVariant("w2", "\ud800", label="B")],
                                ["A", "B"]).status == "incomplete_construction"
    lax = [MatchedVariant("w1", seen, scorer=lambda a: "yes" if a == "A" else ""),
           MatchedVariant("w2", seen, scorer=lambda a: "yes" if a == "B" else "")]
    assert check_matched_inputs("r", lax, ["A", "B"]).status == "wrong_oracle"
    none_no_oracle = [MatchedVariant("w1", None), MatchedVariant("w2", seen, label="B")]  # type: ignore[arg-type]
    reasons = check_matched_inputs("r", none_no_oracle, ["A", "B"]).reasons
    assert any("no label or scorer" in m for _, m in reasons)
