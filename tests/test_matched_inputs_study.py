"""The matched-input study: VenueChoice controls, the shortcut replay, and the SILO-style check.

Third-party data is never needed: the SILO-BENCH check runs here on a tiny
original fixture in the same schema (``tests/fixtures/silo_like``).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from grapevine.envs.venue_choice import VenueChoice
from studies.matched_inputs import silo, silo_vote, venue
from studies.matched_inputs.__main__ import main as demo_main

FIXTURE = Path(__file__).parent / "fixtures/silo_like/I-04_tiny.json"


class TestVenueControls:
    def test_the_example_group_is_matched_and_balanced(self) -> None:
        task = VenueChoice().generate(10000)
        variants, edits, excluded = venue.group(task, 0)
        assert not excluded and len(variants) == 4
        result = venue.check_group(variants, 0)
        assert result.ok and result.accuracy_bound == 0.25
        assert {e["holder"] for edit in edits for e in edit["edited"]} == {1}
        venues = {e["before"].split()[0] for e in edits[0]["edited"]}
        assert venues == {"Yardley", "Marchetti"}

    def test_the_generator_is_untouched(self) -> None:
        a = VenueChoice().generate(10000)
        venue.group(a, 0)
        assert VenueChoice().generate(10000) == a

    def test_the_target_never_sees_the_edit_and_the_holder_does(self) -> None:
        task = VenueChoice().generate(10003)
        variants, edits, _ = venue.group(task, 2)
        for variant, edit in zip(variants[1:], edits, strict=True):
            assert venue.visible(variant, 2) == venue.visible(task, 2)
            holder = edit["edited"][0]["holder"]
            assert venue.visible(variant, holder) != venue.visible(task, holder)
            assert "venue_choice-10003" not in venue.visible(variant, 2)

    def test_a_contradictory_label_is_caught(self) -> None:
        task = VenueChoice().generate(10000)
        variants, _, _ = venue.group(task, 0)
        bad = copy.copy(variants)
        from dataclasses import replace

        bad[1] = replace(bad[1], gold_answer=bad[0].gold_answer)  # scorer now disagrees with the text
        assert venue.check_group(bad, 0).status == "wrong_oracle"

    def test_the_neutral_swap_keeps_the_answer(self) -> None:
        task = VenueChoice().generate(10000)
        swapped, _ = venue.neutral_swap(task, 0)
        assert swapped is not None
        assert venue.winner_from_text(swapped) == task.gold_answer
        assert venue.check_group([task, swapped], 0).status == "unbalanced"

    def test_a_corrupted_variant_fails_validation(self) -> None:
        from dataclasses import replace

        task = VenueChoice().generate(10000)
        variants, _, _ = venue.group(task, 0)
        with pytest.raises(AssertionError):
            venue.validate(task, replace(variants[1], gold_answer=task.gold_answer), task.gold_answer)


class TestSiloStyleCheck:
    def test_pairs_and_locally_decisive_roles(self) -> None:
        case = json.loads(FIXTURE.read_text())
        result = silo.check_case(case)
        assert result["answer"] is True
        assert (result["pairs"], result["locally_decisive"], result["prompt_bytes_verified"]) == (2, 1, 3)

    def test_an_all_clear_case_gets_a_pair_per_role(self) -> None:
        case = json.loads(FIXTURE.read_text())
        shard = ["warn: fan", "ok: probe"]
        case["agent_configs"][1]["input_shard"] = repr(shard)
        case["agent_configs"][1]["user_prompt"] = silo.render(case, 1, repr(shard))
        case["expected_output"]["per_agent_values"] = [False] * 3
        result = silo.check_case(case)
        assert (result["answer"], result["pairs"], result["locally_decisive"]) == (False, 3, 0)

    def test_a_prompt_that_does_not_re_render_is_refused(self) -> None:
        case = json.loads(FIXTURE.read_text())
        case["agent_configs"][0]["user_prompt"] += " "
        with pytest.raises(ValueError, match="re-render"):
            silo.check_case(case)

    def test_a_wrong_stored_answer_is_refused(self) -> None:
        case = json.loads(FIXTURE.read_text())
        case["expected_output"]["per_agent_values"] = [False] * 3
        with pytest.raises(ValueError, match="disagree"):
            silo.check_case(case)

    def test_an_unpinned_checkout_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="missing"):
            silo.verify_pins(tmp_path)


def _vote_case(shards: list[list[str]], answer: str) -> dict[str, object]:
    """An original case in the upstream schema; no upstream text."""
    template = "Agent {agent_id} holds {input_shard}. Who has most votes?"
    case: dict[str, object] = {
        "case_id": "vote", "task_description": template,
        "agent_configs": [{"agent_id": i, "input_shard": repr(s)} for i, s in enumerate(shards)],
        "expected_output": {"per_agent_values": [answer] * len(shards)},
    }
    for i, conf in enumerate(case["agent_configs"]):  # type: ignore[arg-type,var-annotated]
        conf["user_prompt"] = silo.render(case, i, conf["input_shard"])
    return case


def _score(submissions: list[dict[str, object]], expected: dict[str, list[str]]) -> float:
    gold = expected["per_agent_values"]
    return sum(s["answer"] == gold[s["agent_id"]] for s in submissions) / len(gold)  # type: ignore[index]


def _system(protocol: str, agent: int, n: int) -> str:
    return f"{protocol}: you are {agent} of {n}"


class TestSiloStyleVote:
    def test_a_majority_in_every_shard_needs_no_messages_but_can_be_matched(self) -> None:
        result = silo_vote.check_case(_vote_case([["x", "x", "y"]] * 4, "x"), _score, _system)
        assert (result["local_rule_right"], result["local_rule_success_rate"]) == (4, 1.0)
        assert (result["matched_roles"], result["accuracy_bounds"]) == (4, [0.5])

    def test_a_spread_vote_defeats_the_local_rule(self) -> None:
        # x wins 5-4 although two shards lean y; one shard ties and submits nothing.
        case = _vote_case([["x", "x", "x", "x"], ["y", "y"], ["y", "y"], ["x", "z"]], "x")
        result = silo_vote.check_case(case, _score, _system)
        assert (result["local_rule_right"], result["local_rule_tied"]) == (1, 1)
        assert result["local_rule_success_rate"] == 0.25

    def test_a_role_the_others_cannot_outvote_is_reported(self) -> None:
        case = _vote_case([["x", "x", "x"], ["x", "y"], ["y"]], "x")
        result = silo_vote.check_case(case, _score, _system)
        assert {f["agent"] for f in result["not_constructible"]} >= {0}
        assert result["matched_roles"] + len(result["not_constructible"]) == 3

    def test_a_wrong_stored_answer_is_refused(self) -> None:
        with pytest.raises(ValueError, match="disagree"):
            silo_vote.check_case(_vote_case([["x", "x"], ["y"]], "y"), _score, _system)

    def test_no_upstream_code_runs_from_an_unpinned_checkout(self, tmp_path: Path) -> None:
        (tmp_path / "src/utils").mkdir(parents=True)
        (tmp_path / "src/utils/metrics.py").write_text("raise SystemExit('ran')")
        with pytest.raises(ValueError, match="missing"):
            silo_vote.measure(tmp_path)


def test_the_committed_results_match_a_fresh_run() -> None:
    assert demo_main(["--check"]) == 0
