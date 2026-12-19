"""Deterministic aggregates for ``docs/claims.yaml`` that no committed file stores.

Each function reads committed files only, calls no model, and returns a dict a
claim's template is rendered from.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def v0_prompt_freeze() -> dict[str, Any]:
    """How many digests freeze the v0 prompts, and how many episodes they cover.

    Returns:
        dict[str, Any]: ``digests`` and ``episodes``.
    """
    golden = json.loads(
        (ROOT / "studies/underspecification/prompts_golden.json").read_text(encoding="utf-8")
    )
    conditions = golden["conditions"]
    return {
        "digests": len(conditions),
        "episodes": sum(int(c["n_episodes"]) for c in conditions.values()),
    }


def v2_luna_no_communication_max() -> dict[str, Any]:
    """The highest ``no_communication`` cell for the two luna models, both objectives.

    Returns:
        dict[str, Any]: ``correct`` and ``n`` of that cell.
    """
    results = json.loads(
        (ROOT / "studies/v2_eval/runs/20261116T091238Z_primary/results.json").read_text(encoding="utf-8")
    )
    cells = [results["cells"][m][f"no_communication/{o}"]
             for m in ("gpt-5.6-luna", "gpt-6-luna") for o in ("stated", "unstated")]
    top = max(cells, key=lambda c: c["correct"])
    return {"correct": top["correct"], "n": top["n"]}


def control_first_option_1200() -> dict[str, Any]:
    """``first_option`` on the clean control at seed range 1200: the one nominal false alarm.

    Returns:
        dict[str, Any]: ``n_correct`` and ``n`` of that shortcut probe.
    """
    import sys

    sys.path.insert(0, str(ROOT / "tests"))
    from fixtures.flawed_envs import CLEAN_CONTROL  # type: ignore[import-not-found]

    from grapevine import audit

    rows = audit(CLEAN_CONTROL, n_tasks=200, seed=1200).get("shortcuts").detail["shortcuts"]
    row = next(r for r in rows if r["name"] == "first_option")
    return {"n_correct": row["n_correct"], "n": row["n"]}


def shortcut_rule_bounds() -> dict[str, float]:
    """The statistics behind the reliable-shortcut rule (``docs/validity-card.md``).

    Returns:
        dict[str, float]: Chance of 20 lucky commitments, its union bound over 19
        probes, and the two-sided 95% Clopper-Pearson lower bound on accuracy
        when committing, for 20 and 200 right out of as many.
    """
    return {
        "luck_20": 0.25 ** 20,
        "union_19": 19 * 0.25 ** 20,
        "lower_20": 0.025 ** (1 / 20),
        "lower_200": 0.025 ** (1 / 200),
    }


def first_note_rule() -> dict[str, float]:
    """A4: "answer with the venue in my first private note", before and after re-ordering.

    Role views, not independent trials: three agents share each of 200 tasks.

    Returns:
        dict[str, float]: Views right on ``venue_choice`` as shipped and with the
        gold-naming notes first, the number of views, and the share of
        ``hidden_profile_v2``'s private mentions that name gold (seeds 0-199).
    """
    from grapevine import get_environment
    from grapevine.audit.solvers import mention_order

    venue, v2 = get_environment("venue_choice"), get_environment("hidden_profile_v2")
    shipped = first = views = 0
    shares: list[float] = []
    for seed in range(200):
        task = venue.generate(seed)
        for view in task.views:
            notes = [u.text for u in view.private]
            moved = sorted(notes, key=lambda t: task.gold_answer not in t)
            shipped += mention_order(notes[0], task.answer_space) == [[task.gold_answer]]
            first += mention_order(moved[0], task.answer_space) == [[task.gold_answer]]
            views += 1
        other = v2.generate(seed)
        for view in other.views:
            named = mention_order("\n".join(u.text for u in view.private), other.answer_space)
            shares.append(sum(m == [other.gold_answer] for m in named) / len(named))
    return {"shipped": shipped, "gold_notes_first": first, "views": views,
            "v2_random_private_mention": sum(shares) / len(shares)}
