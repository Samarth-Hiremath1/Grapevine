"""Matched variants: could one role answer without the information it was meant to need?

Give one fixed role several variants of a task. In each, the caller serialises
*every input that role can see before it receives a message* -- system text,
its role, option order, public context, its own notes, visible tool state --
and says what the correct answer is, either as a recomputed label or as a
scorer. If every variant shows that role the same bytes while the correct
answers differ, no policy restricted to that role's input can tell the variants
apart, so whatever it answers is right in only some of them.

:func:`check_matched_inputs` checks exactly that construction, and nothing
more:

* **incomplete construction** -- too few variants, a missing or empty input, a
  duplicate id, a variant id that appears inside the visible input, or no
  oracle;
* **wrong oracle** -- a label outside the declared answer set, a scorer that
  accepts no answer or several, or a label and scorer that disagree;
* **changed visible input** -- the serialisations differ, with the first
  differing byte as the failure example;
* **unbalanced** -- the correct answers are not each declared answer exactly
  once, so the 1/k bound below is not earned.

The bound, when the variants are matched and balanced over ``k`` answers:
choose one of the ``k`` variants uniformly at random. Any policy restricted to
the role's input sees identical bytes in all of them, so its probabilities over
the ``k`` answers sum to at most one and its expected accuracy is at most
``1/k``. For any matched construction the result reports the general bound,
the largest share of variants that one answer is correct in.

This says nothing about the original task distribution, a team vote,
persistent state, tools that reveal hidden state, or whether an agent actually
uses messages. Nothing here calls a model, judges similarity, or knows any
benchmark by name. Keep hidden state, variant identifiers and answer keys out
of the visible serialisation; the check refuses a variant id it finds there.

Example:
    >>> from grapevine import MatchedVariant, check_matched_inputs
    >>> seen = "Options: A, B\\nYour note: A has a hall."
    >>> r = check_matched_inputs("agent 0", [MatchedVariant("w1", seen, label="A"),
    ...                                      MatchedVariant("w2", seen, label="B")], ["A", "B"])
    >>> r.status, r.accuracy_bound
    ('matched', 0.5)
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

__all__ = ["MatchedInputResult", "MatchedVariant", "check_matched_inputs"]

#: Statuses, most fundamental first. ``matched`` is the only success.
STATUSES = (
    "incomplete_construction",
    "wrong_oracle",
    "changed_visible_input",
    "unbalanced",
    "matched",
)

_EXCERPT = 24


@dataclass(frozen=True)
class MatchedVariant:
    """One variant of a task, as one fixed role sees it.

    Attributes:
        variant_id: Unique among the variants. Must not appear in ``visible``.
        visible: The exact serialisation of everything the role can see before
            receiving any message. ``str`` is compared as UTF-8 bytes.
        label: The correct answer, recomputed from the variant's hidden state.
        scorer: Alternatively, or as well, a function returning whether an
            answer is correct. It is called once per declared answer.
    """

    variant_id: str
    visible: str | bytes | None
    label: str | None = None
    scorer: Callable[[str], bool] | None = None


@dataclass(frozen=True)
class MatchedInputResult:
    """What :func:`check_matched_inputs` found.

    Attributes:
        role: The role checked.
        status: The most fundamental problem found, or ``"matched"``.
        ok: True when ``status`` is ``"matched"``.
        n_variants: Variants supplied.
        reasons: Every problem found, ``(status, message)``, in check order.
        counts: Problems per status.
        answers: The correct answer per variant id, where the oracle gave one.
        accuracy_bound: For identical inputs with valid oracles, the largest
            share of variants in which one answer is correct: the best expected
            accuracy of any policy restricted to this input under a uniform
            choice of variant. ``None`` when the construction does not support
            a bound.
        balanced: True when each declared answer is correct in exactly one
            variant, so the bound is ``1/k``.
        failure_example: The smallest example of the first problem, or ``None``.
    """

    role: str
    status: str
    n_variants: int
    reasons: tuple[tuple[str, str], ...]
    counts: dict[str, int]
    answers: dict[str, str]
    accuracy_bound: float | None
    balanced: bool
    failure_example: dict[str, Any] | None = field(default=None)

    @property
    def ok(self) -> bool:
        """True when the variants are matched and balanced."""
        return self.status == "matched"

    def to_dict(self) -> dict[str, Any]:
        """JSON-ready form."""
        return {
            "role": self.role,
            "status": self.status,
            "ok": self.ok,
            "n_variants": self.n_variants,
            "reasons": [list(r) for r in self.reasons],
            "counts": dict(self.counts),
            "answers": dict(self.answers),
            "accuracy_bound": self.accuracy_bound,
            "balanced": self.balanced,
            "failure_example": self.failure_example,
        }


def _bytes(visible: str | bytes) -> bytes:
    return visible.encode("utf-8") if isinstance(visible, str) else bytes(visible)


def _first_difference(a: bytes, b: bytes) -> int:
    for i, (x, y) in enumerate(zip(a, b, strict=False)):
        if x != y:
            return i
    return min(len(a), len(b))


def check_matched_inputs(
    role: str,
    variants: Sequence[MatchedVariant],
    answer_set: Sequence[str],
    *,
    require_balanced: bool = True,
) -> MatchedInputResult:
    """Check that one role sees identical input in variants with different answers.

    Args:
        role: The fixed role, as a label for the result.
        variants: The variants, each with the role's visible serialisation and
            an oracle.
        answer_set: Every answer the role may give, as declared by the caller.
        require_balanced: Require each declared answer to be correct in exactly
            one variant. With ``False``, an unbalanced construction is reported
            with its general bound instead of failing.

    Returns:
        A :class:`MatchedInputResult`.
    """
    reasons: list[tuple[str, str]] = []
    example: dict[str, Any] | None = None

    def flag(status: str, message: str, detail: dict[str, Any] | None = None) -> None:
        nonlocal example
        reasons.append((status, message))
        if example is None:
            example = {"status": status, "message": message, **(detail or {})}

    answers_declared = list(answer_set)
    if not answers_declared or any(not isinstance(a, str) or not a for a in answers_declared):
        flag("incomplete_construction", "the answer set is empty or has an empty answer")
    if len(set(answers_declared)) != len(answers_declared):
        flag("incomplete_construction", "the answer set has duplicates")
    if len(variants) < 2:
        flag("incomplete_construction", f"{len(variants)} variant(s); at least 2 are needed")
    ids = [v.variant_id for v in variants]
    for vid, n in Counter(ids).items():
        if n > 1 or not vid:
            flag("incomplete_construction", f"variant id {vid!r} is empty or repeated",
                 {"variant": vid})

    blobs: dict[str, bytes] = {}
    for v in variants:
        if v.visible is None or len(_bytes(v.visible)) == 0:
            flag("incomplete_construction", f"variant {v.variant_id!r} has no visible input",
                 {"variant": v.variant_id})
            continue
        blob = _bytes(v.visible)
        blobs[v.variant_id] = blob
        for other in ids:
            if other and other.encode("utf-8") in blob:
                flag("incomplete_construction",
                     f"variant id {other!r} appears in the visible input of {v.variant_id!r}",
                     {"variant": v.variant_id, "leaked_id": other})
        if v.label is None and v.scorer is None:
            flag("incomplete_construction", f"variant {v.variant_id!r} has no label or scorer",
                 {"variant": v.variant_id})

    answers: dict[str, str] = {}
    for v in variants:
        correct: set[str] | None = None
        if v.scorer is not None:
            try:
                correct = {a for a in answers_declared if bool(v.scorer(a))}
            except Exception as exc:  # noqa: BLE001 -- a broken oracle is a finding
                flag("wrong_oracle", f"the scorer of {v.variant_id!r} raised {type(exc).__name__}",
                     {"variant": v.variant_id})
                continue
            if len(correct) != 1:
                flag("wrong_oracle",
                     f"the scorer of {v.variant_id!r} accepts {len(correct)} declared answers",
                     {"variant": v.variant_id, "accepted": sorted(correct)})
                continue
        if v.label is not None:
            if v.label not in answers_declared:
                flag("wrong_oracle", f"the label of {v.variant_id!r} is not a declared answer",
                     {"variant": v.variant_id, "label": v.label})
                continue
            if correct is not None and correct != {v.label}:
                flag("wrong_oracle",
                     f"the label of {v.variant_id!r} contradicts its scorer",
                     {"variant": v.variant_id, "label": v.label, "scorer_accepts": sorted(correct)})
                continue
            correct = {v.label}
        if correct:
            answers[v.variant_id] = next(iter(correct))

    if len(blobs) >= 2:
        ref_id, ref = next(iter(blobs.items()))
        for vid, blob in blobs.items():
            if blob == ref:
                continue
            at = _first_difference(ref, blob)
            flag("changed_visible_input",
                 f"{vid!r} differs from {ref_id!r} at byte {at}",
                 {"variants": [ref_id, vid], "offset": at,
                  "lengths": [len(ref), len(blob)],
                  "excerpts": [ref[max(0, at - _EXCERPT): at + _EXCERPT].decode("utf-8", "replace"),
                               blob[max(0, at - _EXCERPT): at + _EXCERPT].decode("utf-8", "replace")]})

    tally = Counter(answers.values())
    balanced = (
        len(answers) == len(variants)
        and set(tally) == set(answers_declared)
        and all(n == 1 for n in tally.values())
    )
    if require_balanced and not balanced and answers:
        repeated = sorted(a for a, n in tally.items() if n > 1)
        missing = sorted(set(answers_declared) - set(tally))
        flag("unbalanced",
             f"correct answers are not each declared answer exactly once "
             f"(repeated: {repeated or 'none'}; never correct: {missing or 'none'})",
             {"repeated": repeated, "never_correct": missing})

    counts = {s: sum(1 for r, _ in reasons if r == s) for s in STATUSES[:-1]}
    status = next((s for s in STATUSES[:-1] if counts[s]), "matched")
    blocking = counts["incomplete_construction"] or counts["wrong_oracle"] or counts["changed_visible_input"]
    bound = None if blocking or not answers else max(tally.values()) / len(answers)
    return MatchedInputResult(
        role=role,
        status=status,
        n_variants=len(variants),
        reasons=tuple(reasons),
        counts=counts,
        answers=answers,
        accuracy_bound=bound,
        balanced=balanced and not blocking,
        failure_example=example,
    )
