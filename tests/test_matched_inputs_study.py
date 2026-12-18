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
from studies.matched_inputs import silo, venue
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


def test_the_committed_results_match_a_fresh_run() -> None:
    assert demo_main(["--check"]) == 0
