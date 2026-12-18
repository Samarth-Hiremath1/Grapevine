"""See a failing shortcut and a matched-input control, offline, in one command.

    uv run python -m studies.matched_inputs            # print the demo
    uv run python -m studies.matched_inputs --check    # verify results.json; CI runs this
    uv run python -m studies.matched_inputs --write    # regenerate results.json

Deterministic, no API key, no network. Reads committed files only.
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path
from typing import Any

from studies.matched_inputs import shortcut, venue

RESULTS = Path(__file__).resolve().parent / "results.json"

BOUND = (
    "Choose one of four variants uniformly at random, where one decision maker's input "
    "is byte-identical in all four and each answer is correct in exactly one. Any policy "
    "restricted to that input has expected accuracy at most 1/4, because its "
    "probabilities over the four possible answers sum to at most one. This says nothing "
    "about the original task distribution, a team vote, persistent state, tools that "
    "reveal hidden state, or whether an agent actually uses messages."
)


def measure() -> dict[str, Any]:
    """Everything the demo prints, as data."""
    return {"shortcut_replay": shortcut.replay(), "venue_matched": venue.measure()}


def _wrap(text: str) -> str:
    return textwrap.fill(text, width=88, subsequent_indent="  ")


def render(result: dict[str, Any]) -> str:
    """The demo as text."""
    s = result["shortcut_replay"]
    v = result["venue_matched"]
    ex = s["example"]
    lines = [
        "1. A failing shortcut (saved v2 prompts, stated no_communication arm)",
        "",
        _wrap(f"Task {ex['task_id']}, gold {ex['gold']}. Agent 0's private notes:"),
        *("     " + line for line in ex["agent0_private_block"].splitlines()),
        _wrap("Solo votes, by model: " + "; ".join(f"{m} {v}" for m, v in ex["votes"].items())
              + f". The rule 'name the option my notes mention, but not the most' picks "
              f"{', '.join(ex['picks'])} for agents 0, 1 and 2."),
        "",
        _wrap(f"Over {s['role_views']} distinct role views ({s['tasks']} tasks x 3 agents; "
              "each prompt was sent byte-identically to all three models and is counted once), that rule, "
              f"read from prompt text alone, is right {s['right']} times, wrong {s['wrong']}, "
              f"abstains {s['abstained']}. Solo votes cast by the models were correct "
              + ", ".join(f"{m} {c['correct']}/{c['cast']}" for m, c in s["team_votes"].items())
              + "; teams of three solo voters were scored correct "
              + ", ".join(f"{c['teams_correct']}/{c['teams']}" for c in s["team_votes"].values())
              + " under the pre-registered rule (a truncated response makes the team wrong; a "
              "three-way tie is broken at random), and had at least two gold votes "
              + ", ".join(f"{c['teams_with_two_gold_votes']}/{c['teams']}" for c in s["team_votes"].values())
              + ". The answer was available to one agent; this does not show any model used the rule."),
        "",
        "2. A matched-input control (venue_choice, constructed in memory)",
        "",
    ]
    e = v["example"]
    lines.append(_wrap(f"{e['task_id']}, target agent {e['target_agent']}, options "
                       f"{e['options']}, original winner {e['original_winner']}."))
    first = e["alternatives"][0]
    lines.append(_wrap(f"To make {first['winner']} win, two notes held by agent "
                       f"{first['edited'][0]['holder']} exchange templates:"))
    for edit in first["edited"]:
        lines += [f"   - {edit['before']}", f"   + {edit['after']}"]
    h = e["helper"]
    lines += [
        _wrap(f"check_matched_inputs on the 4 variants: status {h['status']}, answers "
              f"{sorted(h['answers'].values())}, bound {h['accuracy_bound']}."),
        "",
    ]
    for role, row in v["by_role"].items():
        lines.append(f"   agent {role}: {row['complete']}/{row['tasks']} eval tasks give a matched, "
                     f"balanced group ({row['with_exclusions']} excluded)")
    lines += [
        _wrap(f"   exclusions by reason: {v['exclusions_by_reason']} (listed in results.json)"),
        _wrap(f"Negative control: swapping two hidden neutral notes changed another role's input in "
              f"{v['negative_control']['another_role_input_changed']} of "
              f"{v['negative_control']['constructed']} groups and the answer in "
              f"{v['negative_control']['constructed'] - v['negative_control']['answer_unchanged']}; "
              "a check that only asks whether another role holds different text would accept "
              "all of them. The helper reports them as "
              f"{v['negative_control']['helper_status']}."),
        "",
        "3. The bound",
        "",
        _wrap(BOUND),
        "",
        "These are constructed controls, not natural draws and not model results.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Print, check or write the demo."""
    parser = argparse.ArgumentParser(prog="python -m studies.matched_inputs")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="verify results.json")
    group.add_argument("--write", action="store_true", help="regenerate results.json")
    group.add_argument("--json", action="store_true", help="print the data as JSON")
    args = parser.parse_args(argv)
    result = measure()
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.write:
        RESULTS.write_text(text, encoding="utf-8")
        print(f"wrote {RESULTS}")
        return 0
    if args.check:
        if RESULTS.read_text(encoding="utf-8") != text:
            print("studies/matched_inputs/results.json has drifted", file=sys.stderr)
            return 1
        print("studies/matched_inputs/results.json matches a fresh run")
        return 0
    print(text if args.json else render(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
