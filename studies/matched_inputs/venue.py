"""Constructed matched controls on ``venue_choice``: same input for one role, different answers.

For each evaluation seed and each fixed agent, the target agent's input is held
fixed -- the shared notes, its own notes, the objective and the option order --
and four variants are built: the original task, and one per alternative winner.
Each alternative exchanges the sentence templates of two notes the target never
sees: one supporting note for the original winner and one neutral note for the
alternative. Each note keeps its venue name and unit id, so every block names
every venue exactly as often as before; only which venue has one more
supporting fact changes. The winner is then recomputed from the note text
alone and checked against the environment's scorer.

The edits are made in memory. ``VenueChoice``'s generator is not changed, and
nothing here is a natural draw from it or a model result: these are
constructed controls. A negative control swaps two hidden *neutral* notes
instead, which changes another role's text but not the answer.

What the construction shows is structural: an agent restricted to its own
input cannot tell the four variants apart, so its expected accuracy over a
uniform choice of variant is at most 1/4. It says nothing about what a
trained agent would use; that would take a separate experiment.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from grapevine.audit.solvers import count_mentions
from grapevine.envs.venue_choice import NEUTRAL_FACTS, SUPPORT_FACTS, VENUES, VenueChoice
from grapevine.matched import MatchedInputResult, MatchedVariant, check_matched_inputs
from grapevine.protocol import AgentView, DistributedTask, InfoUnit
from grapevine.rl.rollout import RolloutSettings, answer_messages, opening_messages

ENV = VenueChoice()
EVAL_SEEDS = tuple(ENV.seed_split().eval)

#: Note text -> (kind, template, venue). Every note VenueChoice can emit.
_PARSE: dict[str, tuple[str, str, str]] = {}
for _kind, _pool in (("support", SUPPORT_FACTS), ("neutral", NEUTRAL_FACTS)):
    for _template in _pool:
        for _venue in VENUES:
            _text = _template.format(v=_venue) + "."
            assert _text not in _PARSE, _text
            _PARSE[_text] = (_kind, _template, _venue)


def parse_note(text: str) -> tuple[str, str, str]:
    """Classify a note by template membership: ``(kind, template, venue)``.

    Raises:
        KeyError: If the text is not a VenueChoice template.
    """
    return _PARSE[text]


def winner_from_text(task: DistributedTask) -> str:
    """The answer recomputed from note text alone, ignoring every annotation.

    Raises:
        ValueError: If no single venue has the most supporting notes.
    """
    totals = Counter({o: 0 for o in task.answer_space})
    for unit in task.all_units():
        kind, _, venue = parse_note(unit.text)
        if kind == "support":
            totals[venue] += 1
    top = max(totals.values())
    leaders = [o for o in task.answer_space if totals[o] == top]
    if len(leaders) != 1:
        raise ValueError(f"{task.task_id}: {len(leaders)} venues tie on {top}")
    return leaders[0]


def visible(task: DistributedTask, agent: int) -> str:
    """Everything ``agent`` sees before any message, serialised exactly.

    The ``grapevine.rl`` opening messages and no-history decision messages
    (system and user text, as sent), and the declared ``communication`` prompt
    for that agent. No task id, seed, gold option or annotation.
    """
    settings = RolloutSettings(aggregator=agent)
    parts = [["rl.opening", m.role, m.content] for m in opening_messages(task, agent, settings)]
    parts += [["rl.decision[no history]", m.role, m.content]
              for m in answer_messages(task, (), settings)]
    parts.append(["conditions.communication", "user",
                  ENV.conditions(task)["communication"].prompts[agent]])
    return json.dumps(parts, ensure_ascii=False)


def _mention_profile(task: DistributedTask) -> list[dict[str, int]]:
    blocks = [task.shared_units] + [v.private for v in task.views]
    return [{o: count_mentions("\n".join(u.text for u in b), o) for o in task.answer_space}
            for b in blocks]


def _rebuild(task: DistributedTask, texts: Mapping[str, tuple[str, str | None]], winner: str) -> DistributedTask:
    """``task`` with some units' text and support replaced, gold and required units updated."""
    def edit(u: InfoUnit) -> InfoUnit:
        if u.unit_id in texts:
            text, supports = texts[u.unit_id]
            return replace(u, text=text, supports=supports)
        return u

    views = tuple(AgentView(v.agent_id, tuple(edit(u) for u in v.shared),
                            tuple(edit(u) for u in v.private)) for v in task.views)
    required = tuple(u.unit_id for v in views for u in v.private if u.supports == winner)
    return replace(task, views=views, gold_answer=winner, required_units=required)


def validate(original: DistributedTask, variant: DistributedTask, winner: str) -> None:
    """Every structural invariant the construction claims.

    Raises:
        AssertionError: On any violation.
    """
    assert variant.answer_space == original.answer_space
    for unit in variant.all_units():
        kind, _, venue = parse_note(unit.text)  # template membership
        assert (kind == "support") == (unit.supports is not None), unit.unit_id
        assert unit.supports in (None, venue), unit.unit_id
    assert _mention_profile(variant) == _mention_profile(original), "mention counts moved"
    assert winner_from_text(variant) == winner, "text does not recompute the winner"
    totals = Counter(u.supports for u in variant.all_units() if u.supports)
    assert sorted(totals.values())[-2] + 1 == totals[winner], "winner is not unique by one"
    assert variant.score(winner).correct
    if winner != original.gold_answer:
        assert not variant.score(original.gold_answer).correct
    assert len({u.text for u in variant.all_units()}) == len(variant.all_units()), "duplicate note"


def _hidden(task: DistributedTask, agent: int) -> list[InfoUnit]:
    """Private notes held by agents other than ``agent``, in unit-id order."""
    return sorted((u for v in task.views if v.agent_id != agent for u in v.private),
                  key=lambda u: u.unit_id)


def alternative(task: DistributedTask, agent: int, new_winner: str) -> tuple[DistributedTask | None, dict[str, Any]]:
    """Make ``new_winner`` win by exchanging two hidden notes' templates.

    Returns:
        The variant, or ``None`` with the exclusion reason, and a record of the
        edit.
    """
    gold = task.gold_answer
    hidden = _hidden(task, agent)
    support = next((u for u in hidden if u.supports == gold), None)
    neutral = next((u for u in hidden if u.supports is None and parse_note(u.text)[2] == new_winner), None)
    record: dict[str, Any] = {"task_id": task.task_id, "agent": agent, "alternative": new_winner}
    if support is None:
        return None, {**record, "reason": "no_hidden_support_for_original_winner"}
    if neutral is None:
        return None, {**record, "reason": "no_hidden_neutral_for_alternative"}
    _, s_template, _ = parse_note(support.text)
    _, n_template, _ = parse_note(neutral.text)
    texts = {
        support.unit_id: (n_template.format(v=gold) + ".", None),
        neutral.unit_id: (s_template.format(v=new_winner) + ".", new_winner),
    }
    variant = _rebuild(task, texts, new_winner)
    validate(task, variant, new_winner)
    holders = {u.unit_id: v.agent_id for v in task.views for u in v.private}
    return variant, {**record, "edited": [
        {"unit_id": support.unit_id, "holder": holders[support.unit_id],
         "before": support.text, "after": texts[support.unit_id][0]},
        {"unit_id": neutral.unit_id, "holder": holders[neutral.unit_id],
         "before": neutral.text, "after": texts[neutral.unit_id][0]},
    ]}


def neutral_swap(task: DistributedTask, agent: int) -> tuple[DistributedTask | None, dict[str, Any]]:
    """Negative control: exchange the templates of two hidden neutral notes naming different venues."""
    hidden = [u for u in _hidden(task, agent) if u.supports is None]
    record: dict[str, Any] = {"task_id": task.task_id, "agent": agent}
    for i, a in enumerate(hidden):
        for b in hidden[i + 1:]:
            _, ta, va = parse_note(a.text)
            _, tb, vb = parse_note(b.text)
            if va != vb:
                texts = {a.unit_id: (tb.format(v=va) + ".", None),
                         b.unit_id: (ta.format(v=vb) + ".", None)}
                variant = _rebuild(task, texts, task.gold_answer)
                validate(task, variant, task.gold_answer)
                return variant, {**record, "edited": [a.unit_id, b.unit_id]}
    return None, {**record, "reason": "no_two_hidden_neutral_notes_for_different_venues"}


def group(task: DistributedTask, agent: int) -> tuple[list[DistributedTask], list[dict[str, Any]], list[dict[str, Any]]]:
    """The original plus one variant per alternative winner; exclusions listed."""
    variants = [task]
    edits: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for option in task.answer_space:
        if option == task.gold_answer:
            continue
        variant, record = alternative(task, agent, option)
        if variant is None:
            excluded.append(record)
        else:
            variants.append(variant)
            edits.append(record)
    return variants, edits, excluded


def check_group(variants: Sequence[DistributedTask], agent: int) -> MatchedInputResult:
    """Run the public helper on one group, with labels recomputed from text."""
    def scorer(task: DistributedTask) -> Callable[[str], bool]:
        return lambda answer: task.score(answer).correct

    return check_matched_inputs(
        f"agent {agent}",
        [MatchedVariant(f"variant-{i}", visible(t, agent), label=winner_from_text(t),
                        scorer=scorer(t))
         for i, t in enumerate(variants)],
        variants[0].answer_space,
    )


def measure(seeds: Sequence[int] = EVAL_SEEDS) -> dict[str, Any]:
    """Build and check every group on ``seeds``; deterministic.

    Returns:
        Counts by role, every exclusion, the negative control, and one example.
    """
    by_role: dict[str, dict[str, Any]] = {}
    exclusions: list[dict[str, Any]] = []
    control: dict[str, int] = {"constructed": 0, "excluded": 0, "target_input_unchanged": 0,
                               "another_role_input_changed": 0, "answer_unchanged": 0}
    helper_status: Counter[str] = Counter()
    other_role_differs = 0
    for agent in range(3):
        row = {"tasks": 0, "complete": 0, "with_exclusions": 0, "matched": 0,
               "bound_quarter": 0, "edited_roles_see_a_difference": 0, "alternatives_built": 0}
        for seed in seeds:
            task = ENV.generate(seed)
            row["tasks"] += 1
            variants, edits, excluded = group(task, agent)
            exclusions += excluded
            row["alternatives_built"] += len(edits)
            for record, variant in zip(edits, variants[1:], strict=True):
                holders = {e["holder"] for e in record["edited"]}
                if all(visible(variant, h) != visible(task, h) for h in holders):
                    row["edited_roles_see_a_difference"] += 1
                    other_role_differs += 1
            if excluded:
                row["with_exclusions"] += 1
                continue
            row["complete"] += 1
            result = check_group(variants, agent)
            row["matched"] += result.ok
            row["bound_quarter"] += result.accuracy_bound == 0.25

            swapped, record = neutral_swap(task, agent)
            if swapped is None:
                control["excluded"] += 1
                exclusions.append({**record, "alternative": None})
                continue
            control["constructed"] += 1
            control["target_input_unchanged"] += visible(swapped, agent) == visible(task, agent)
            control["another_role_input_changed"] += any(
                visible(swapped, h) != visible(task, h) for h in range(3) if h != agent)
            control["answer_unchanged"] += winner_from_text(swapped) == task.gold_answer
            pair = check_group([task, swapped], agent)
            helper_status[pair.status] += 1
        by_role[str(agent)] = row
    return {
        "label": "constructed controls on venue_choice v1; not natural draws, not model results",
        "seeds": [seeds[0], seeds[-1] + 1],
        "by_role": by_role,
        "exclusions_by_reason": dict(Counter(e["reason"] for e in exclusions)),
        "exclusions": exclusions,
        "negative_control": {**control, "helper_status": dict(helper_status)},
        "edits_where_every_edited_role_sees_a_difference": other_role_differs,
        "example": example(),
    }


def example(seed: int = 10000, agent: int = 0) -> dict[str, Any]:
    """One readable group: the two changed sentences for each alternative."""
    task = ENV.generate(seed)
    variants, edits, excluded = group(task, agent)
    result = check_group(variants, agent)
    return {
        "task_id": task.task_id,
        "target_agent": agent,
        "options": list(task.answer_space),
        "original_winner": task.gold_answer,
        "alternatives": [{"winner": e["alternative"], "edited": e["edited"]} for e in edits],
        "excluded": excluded,
        "helper": result.to_dict(),
    }
