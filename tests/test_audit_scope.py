"""Regression tests for the v0.3 evidence fixes: scope, validation and outcomes.

Each class reproduces a defect found in review against the v0.2 code, with a
deliberately planted mutant, and pins the corrected behaviour:

* ``objective`` and ``condition_diff`` looked only at ``ctx.tasks[0]``;
* nothing looked for an answer key written into the exposed prompt text;
* ``--only`` and ``alpha`` were not validated, and every check ran before the
  selection was applied;
* a card with nothing but skipped or inconclusive checks printed "passed".
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import replace

import pytest

from grapevine.audit import Status, audit
from grapevine.audit import checks as checks_module
from grapevine.audit.checks import CheckContext, run_checks
from grapevine.cli import main
from grapevine.envs.venue_choice import VenueChoice
from grapevine.protocol import Condition, DistributedTask, InfoUnit

N = 200


class _Edited(VenueChoice):
    """VenueChoice with one planted defect in its declared conditions."""

    def __init__(self, defect: str) -> None:
        self.defect = defect

    def conditions(self, task: DistributedTask) -> Mapping[str, Condition]:
        base = super().conditions(task)
        seed = task.metadata["seed"]
        out: dict[str, Condition] = {}
        for name, cond in base.items():
            prompts = list(cond.prompts)
            if self.defect == "drop_rule_after_seed_zero" and seed != 0:
                prompts = [p.replace(task.objective.scoring_rule, "") for p in prompts]
            elif self.defect == "disclose":
                prompts = [p + f"\nCorrect answer: {task.gold_answer}" for p in prompts]
            elif self.defect == "late_leak" and seed == N - 1 and name == "communication":
                prompts[2] = prompts[2] + f"\nCorrect answer: {task.gold_answer}"
            elif self.defect == "wrong_key":
                wrong = next(o for o in task.answer_space if o != task.gold_answer)
                prompts = [p + f"\nCorrect answer: {wrong}" for p in prompts]
            elif self.defect == "empty_prompt" and seed == 3 and name == "full_info":
                prompts = [""]
            elif self.defect == "missing_arm" and seed == 5 and name == "full_info":
                continue
            out[name] = replace(cond, prompts=tuple(prompts))
        if self.defect == "no_conditions_on_one_task" and seed == 7:
            return {}
        return out


class _UnitLeak(VenueChoice):
    """Writes the key into a shared unit and declares no conditions.

    Only the RL prompt builders expose it, so only a check that renders them
    can see it.
    """

    def generate(self, seed: int) -> DistributedTask:
        task = super().generate(seed)
        key = InfoUnit("key", f"Correct answer: {task.gold_answer}")
        views = tuple(replace(v, shared=v.shared + (key,)) for v in task.views)
        return replace(task, views=views)

    def conditions(self, task: DistributedTask) -> Mapping[str, Condition]:
        return {}


@pytest.fixture(scope="module")
def base_card():  # type: ignore[no-untyped-def]
    return audit(VenueChoice(), n_tasks=N, seed=0)


class TestEveryTaskIsChecked:
    def test_objective_dropped_after_the_first_task_is_caught(self) -> None:
        card = audit(_Edited("drop_rule_after_seed_zero"), n_tasks=N, seed=0)
        result = card.get("objective")
        assert result.status is Status.FAIL
        assert result.detail["n_tasks_checked"] == N
        assert result.detail["tasks_failing"] == N - 1
        assert "venue_choice-1" in result.detail["failing_task_ids_sample"]
        assert "venue_choice-0" not in result.detail["failing_task_ids_sample"]
        rows = {r["condition"]: r for r in result.detail["conditions"]}
        # 199 tasks x 1 prompt and 199 x 3 prompts lack the rule.
        assert rows["full_info"]["prompts_missing_scoring_rule"] == N - 1
        assert rows["communication"]["prompts_missing_scoring_rule"] == 3 * (N - 1)

    def test_an_empty_prompt_is_a_failure(self) -> None:
        result = audit(_Edited("empty_prompt"), n_tasks=N, seed=0).get("objective")
        assert result.status is Status.FAIL
        assert result.detail["tasks_failing"] == 1
        assert result.detail["failing_task_ids_sample"] == ["venue_choice-3"]
        rows = {r["condition"]: r for r in result.detail["conditions"]}
        assert rows["full_info"]["empty_prompts"] == 1

    def test_a_missing_arm_on_one_task_is_a_failure(self) -> None:
        result = audit(_Edited("missing_arm"), n_tasks=N, seed=0).get("objective")
        assert result.status is Status.FAIL
        assert result.detail["tasks_missing_a_condition"] == 1
        assert result.detail["failing_task_ids_sample"] == ["venue_choice-5"]

    def test_no_conditions_on_one_task_is_a_failure_not_a_skip(self) -> None:
        result = audit(_Edited("no_conditions_on_one_task"), n_tasks=N, seed=0).get("objective")
        assert result.status is Status.FAIL
        assert result.detail["tasks_missing_a_condition"] == 1

    def test_condition_diff_runs_on_every_task(self, base_card) -> None:  # type: ignore[no-untyped-def]
        result = base_card.get("condition_diff")
        assert result.status is Status.PASS
        assert result.detail["n_tasks_checked"] == N


class TestAnswerDisclosure:
    def test_clean_prompts_pass_with_ordinary_mentions(self, base_card) -> None:  # type: ignore[no-untyped-def]
        result = base_card.get("answer_disclosure")
        assert result.status is Status.PASS
        assert result.detail["n_tasks_checked"] == N
        paths = result.detail["paths"]
        assert {p["path"] for p in paths} >= {
            "conditions", "rl.opening_messages", "rl.answer_messages[no history]"
        }
        assert any("not covered" in s for s in result.detail["not_covered"])

    def test_a_key_appended_to_every_prompt_fails(self) -> None:
        result = audit(_Edited("disclose"), n_tasks=N, seed=0).get("answer_disclosure")
        assert result.status is Status.FAIL
        assert result.detail["tasks_with_disclosure"] == N

    def test_a_single_late_leak_fails(self) -> None:
        result = audit(_Edited("late_leak"), n_tasks=N, seed=0).get("answer_disclosure")
        assert result.status is Status.FAIL
        assert result.detail["tasks_with_disclosure"] == 1
        assert result.detail["disclosing_task_ids_sample"] == [f"venue_choice-{N - 1}"]
        example = result.detail["first_example"]
        assert example["path"] == "conditions" and example["condition"] == "communication"
        assert example["prompt_index"] == 2

    def test_a_key_naming_a_wrong_option_is_reported_not_failed(self) -> None:
        result = audit(_Edited("wrong_key"), n_tasks=N, seed=0).get("answer_disclosure")
        assert result.status is Status.PASS
        assert result.detail["tasks_with_keyed_non_gold_line"] == N

    def test_the_rl_builders_are_checked_even_without_conditions(self) -> None:
        card = audit(_UnitLeak(), n_tasks=40, seed=0)
        result = card.get("answer_disclosure")
        assert result.status is Status.FAIL
        assert result.detail["first_example"]["path"].startswith("rl.")

    def test_the_mutants_no_longer_produce_the_base_card(self, base_card) -> None:  # type: ignore[no-untyped-def]
        for defect in ("disclose", "drop_rule_after_seed_zero"):
            card = audit(_Edited(defect), n_tasks=N, seed=0)
            assert not card.passed, defect
            assert card.content_hash() != base_card.content_hash(), defect


class TestInputsDigest:
    def test_digest_is_stable_and_scoped(self, base_card) -> None:  # type: ignore[no-untyped-def]
        again = audit(VenueChoice(), n_tasks=N, seed=0)
        inputs = base_card.to_dict()["inputs"]
        assert inputs == again.to_dict()["inputs"]
        assert len(inputs["digest"]) == 64
        assert inputs["alpha"] == 0.05
        assert "hash detects drift" in inputs["note"]

    def test_digest_moves_with_prompts_alpha_and_selection(self, base_card) -> None:  # type: ignore[no-untyped-def]
        digest = base_card.to_dict()["inputs"]["digest"]
        assert audit(_Edited("drop_rule_after_seed_zero"), n_tasks=N).to_dict()["inputs"]["digest"] != digest
        assert audit(VenueChoice(), n_tasks=N, alpha=0.01).to_dict()["inputs"]["digest"] != digest
        assert audit(VenueChoice(), n_tasks=N, only=("leak",)).to_dict()["inputs"]["digest"] != digest

    def test_prompts_are_not_written_to_the_card(self, base_card) -> None:  # type: ignore[no-untyped-def]
        text = base_card.to_json()
        task = VenueChoice().generate(0)
        assert task.views[1].private[0].text not in text
        assert "Facts only you know" not in text


class TestValidation:
    @pytest.mark.parametrize("only", [(), ("",), ("nope",), ("leak", "nope")])
    def test_bad_selection_is_refused(self, only: tuple[str, ...]) -> None:
        with pytest.raises(ValueError, match="check"):
            audit(VenueChoice(), n_tasks=20, only=only)

    @pytest.mark.parametrize("alpha", [0.0, 1.0, -0.1, 1.5, math.nan, math.inf])
    def test_bad_alpha_is_refused(self, alpha: float) -> None:
        with pytest.raises(ValueError, match="alpha"):
            audit(VenueChoice(), n_tasks=20, alpha=alpha)

    def test_an_empty_batch_is_refused(self) -> None:
        class Empty(VenueChoice):
            def generate_batch(self, n: int, seed: int = 0) -> list[DistributedTask]:
                return []

        with pytest.raises(ValueError, match="no tasks"):
            audit(Empty(), n_tasks=5)
        with pytest.raises(ValueError, match="no tasks"):
            run_checks(CheckContext(env=VenueChoice(), tasks=(), seed=0))

    def test_unselected_checks_do_not_execute(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def explode(ctx: CheckContext):  # type: ignore[no-untyped-def]
            raise AssertionError("an unselected check ran")

        explode.__name__ = "check_leak"
        patched = [explode if fn.__name__ == "check_leak" else fn for fn in checks_module.CHECKS]
        monkeypatch.setattr(checks_module, "CHECKS", patched)
        tasks = tuple(VenueChoice().generate_batch(5, 0))
        results = run_checks(CheckContext(env=VenueChoice(), tasks=tasks, seed=0), only=["seed_split"])
        assert [r.check_id for r in results] == ["seed_split"]


class TestOutcomes:
    def test_selected_subset_reports_partial_coverage(self) -> None:
        card = audit(VenueChoice(), n_tasks=20, only=("seed_split",))
        assert card.outcome == "no_failure"
        assert card.coverage == "partial"
        assert card.to_dict()["selected_checks"] == ["seed_split"]

    def test_inconclusive_required_check_is_insufficient(self) -> None:
        card = audit(VenueChoice(), n_tasks=10)
        assert card.passed  # no confirmed failure
        assert card.outcome == "insufficient"

    def test_skipped_only_is_insufficient(self) -> None:
        class Bare(VenueChoice):
            def conditions(self, task: DistributedTask) -> Mapping[str, Condition]:
                return {}

        card = audit(Bare(), n_tasks=20, only=("objective", "condition_diff"))
        assert card.outcome == "insufficient"

    def test_cli_exit_codes(self, capsys: pytest.CaptureFixture[str]) -> None:
        assert main(["audit", "venue_choice", "--n", "40", "--format", "json"]) == 0
        err = capsys.readouterr().err
        assert "no confirmed failure" in err and "passed" not in err

        assert main(["audit", "venue_choice", "--n", "10", "--format", "json"]) == 3
        err = capsys.readouterr().err
        assert "INSUFFICIENT" in err and "passed" not in err

        assert main(["audit", "hidden_profile", "--n", "50", "--format", "json"]) == 2
        assert "FAILED" in capsys.readouterr().err

        assert main(["audit", "venue_choice", "--n", "40", "--only", "seed_split"]) == 0
        err = capsys.readouterr().err
        assert "partial" in err and "1 of" in err

    @pytest.mark.parametrize("args", [["--only", ","], ["--only", " , "], ["--only", "nope"],
                                      ["--alpha", "0"], ["--alpha", "nan"], ["--n", "0"]])
    def test_cli_rejects_malformed_arguments(self, args: list[str]) -> None:
        with pytest.raises(SystemExit) as exc:
            main(["audit", "venue_choice", *args])
        assert exc.value.code not in (0, None)

    def test_card_json_states_the_outcome(self) -> None:
        payload = json.loads(audit(VenueChoice(), n_tasks=10).to_json())
        assert payload["schema"] == "grapevine.validity_card/2"
        assert payload["outcome"] == "insufficient"
