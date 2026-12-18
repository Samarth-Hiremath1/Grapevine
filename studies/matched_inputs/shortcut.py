"""Replay a private-name heuristic on the saved ``no_communication`` prompts of the v2 primary run.

Exploratory, and read from committed files only: no model is called and the
run is not modified. For each saved user prompt in the stated
``no_communication`` arm, the option list and the agent's private block
("Facts only you know") are parsed from the text alone. The heuristic picks the
unique option that the private block names at least once but less often than
its most-named option, and abstains otherwise. Identical prompts sent to the
three models are collapsed after checking that they are byte-identical.

Success shows the answer was *available* from one agent's prompt text. It does
not show that any model used this rule; the attribution in
``studies/v2_eval/README.md`` stays exploratory. Reading the generator's
support annotations, seeds or task ids would undermine the replay, so only the
prompt text is parsed; the gold option is used only to score the pick.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "studies/v2_eval/runs/20261116T091238Z_primary"

_OPTIONS = re.compile(r"^Choose exactly one of these options: (.+)\.$", re.MULTILINE)
_PRIVATE = re.compile(r"^Facts only you know:\n((?:- .*\n?)+)", re.MULTILINE)


def mentions(text: str, option: str) -> int:
    """Whole-word, case-insensitive mentions of ``option`` in ``text``."""
    return len(re.findall(rf"(?<![A-Za-z]){re.escape(option)}(?![A-Za-z])", text, re.IGNORECASE))


def named_not_most_named(prompt: str) -> str | None:
    """The heuristic, from prompt text alone; ``None`` to abstain.

    Raises:
        ValueError: If the prompt has no option line or no private block.
    """
    options_match = _OPTIONS.search(prompt)
    private_match = _PRIVATE.search(prompt)
    if options_match is None or private_match is None:
        raise ValueError("prompt has no option line or no private block")
    options = [o.strip() for o in options_match.group(1).split(",")]
    counts = {o: mentions(private_match.group(1), o) for o in options}
    top = max(counts.values())
    picks = [o for o in options if 0 < counts[o] < top]
    return picks[0] if len(picks) == 1 else None


def replay(run: Path = RUN) -> dict[str, Any]:
    """Apply the heuristic to every distinct saved role view, and tally team votes.

    Returns:
        Counts, the collapse check, team votes per model on the same tasks, and
        one example.

    Raises:
        ValueError: If copies of one role view differ between models.
    """
    rows = [json.loads(line) for line in (run / "episodes.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    arm = [r for r in rows if r["condition"] == "no_communication" and r["objective"] == "stated"]
    views: dict[tuple[str, int], list[tuple[str, str]]] = defaultdict(list)
    gold: dict[str, str] = {}
    votes: dict[str, Counter[str]] = defaultdict(Counter)
    zero_tasks: dict[str, list[str]] = defaultdict(list)
    for r in arm:
        gold[r["task_id"]] = r["gold"]
        for turn in r["turns"]:
            msgs = {m["role"]: m["content"] for m in turn["messages"]}
            views[(r["task_id"], turn["agent"])].append((msgs["system"], msgs["user"]))
        votes[r["model"]]["correct"] += sum(v == r["gold"] for v in r["votes"])
        votes[r["model"]]["cast"] += len(r["votes"])
        votes[r["model"]]["teams_correct"] += bool(r["correct"])
        # The pre-registered score counts a team with a truncated response as
        # wrong and breaks a three-way tie at random; this raw count asks only
        # whether at least two of the three votes were gold.
        votes[r["model"]]["teams_with_two_gold_votes"] += sum(v == r["gold"] for v in r["votes"]) * 2 > len(r["votes"])
        votes[r["model"]]["teams_truncated"] += bool(r.get("truncated"))
        votes[r["model"]]["teams"] += 1
        if not any(v == r["gold"] for v in r["votes"]):
            zero_tasks[r["model"]].append(r["task_id"])
    copies = Counter(len(v) for v in views.values())
    for key, seen in views.items():
        if len(set(seen)) != 1:
            raise ValueError(f"{key}: the models were sent different prompts")
    picks = {key: named_not_most_named(seen[0][1]) for key, seen in views.items()}
    right = sum(p == gold[t] for (t, _), p in picks.items())
    abstain = sum(p is None for p in picks.values())
    all_zero = sorted(set.intersection(*(set(v) for v in zero_tasks.values()))) if zero_tasks else []
    shortcut_right_on_all_zero = sum(
        all(picks[(t, a)] == gold[t] for a in range(3)) for t in all_zero)
    example_id = "hidden_profile_v2-10000"
    return {
        "label": "exploratory replay on saved prompt text; availability, not use",
        "run": run.name,
        "arm": "no_communication, objective stated",
        "role_views": len(views),
        "tasks": len({t for t, _ in views}),
        "copies_per_view": dict(copies),
        "copies_identical": True,
        "heuristic": "unique option named at least once but less often than the most-named option "
                     "in the agent's private block; abstain otherwise",
        "right": right,
        "wrong": len(views) - right - abstain,
        "abstained": abstain,
        "team_votes": {m: dict(c) for m, c in votes.items()},
        "tasks_with_zero_correct_votes": {m: len(v) for m, v in zero_tasks.items()},
        "tasks_with_zero_correct_votes_in_every_model": len(all_zero),
        "shortcut_right_for_all_three_roles_on_those": shortcut_right_on_all_zero,
        "example": {
            "task_id": example_id,
            "gold": gold[example_id],
            "votes": {r["model"]: r["votes"] for r in arm if r["task_id"] == example_id},
            "picks": [picks[(example_id, a)] for a in range(3)],
            "agent0_private_block": _PRIVATE.search(views[(example_id, 0)][0][1]).group(1).strip(),  # type: ignore[union-attr]
        },
    }
