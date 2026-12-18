"""Regression tests for the gate's inputs, reward_hacking, and the learned probe.

Reproduces, against the v0.2 code:

* ``audit_gate`` accepting an eval-seed audit (``seed=10000``), a range that
  runs past the training split (``seed=4999``), a 10-task audit whose
  power-limited checks were inconclusive, and a NaN reward weight;
* ``reward_hacking`` failing a clean one-task audit on a lucky guess, and failing
  an unshaped reward of weight 2 because its mean exceeded unscaled accuracy;
* the learned single-view probe counting three correlated views per task as
  independent trials.
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from grapevine.audit import Status, audit
from grapevine.envs.venue_choice import VenueChoice
from grapevine.protocol import DistributedTask, ScoreResult
from grapevine.rl.gate import AuditGateError, InsufficientAuditError, audit_gate
from grapevine.rl.rewards import RewardConfig, RewardedEnvironment

ENV = VenueChoice()


class TestGateInputs:
    def test_eval_seeds_are_refused(self) -> None:
        with pytest.raises(ValueError, match="training split"):
            audit_gate(ENV, RewardConfig(), seed=10000)

    def test_a_range_running_past_the_split_is_refused(self) -> None:
        with pytest.raises(ValueError, match="training split"):
            audit_gate(ENV, RewardConfig(), seed=4999, n_tasks=200)

    @pytest.mark.parametrize("n", [0, -5])
    def test_nonpositive_counts_are_refused(self, n: int) -> None:
        with pytest.raises(ValueError, match="n_tasks"):
            audit_gate(ENV, RewardConfig(), n_tasks=n)

    def test_too_few_tasks_is_insufficient_and_not_overridable(self) -> None:
        with pytest.raises(InsufficientAuditError, match="inconclusive"):
            audit_gate(ENV, RewardConfig(), n_tasks=10)
        with pytest.raises(InsufficientAuditError):
            audit_gate(ENV, RewardConfig(), n_tasks=10, allow_flagged=True)

    @pytest.mark.parametrize("weight", [math.nan, math.inf, -math.inf])
    def test_nonfinite_weights_are_refused(self, weight: float) -> None:
        with pytest.raises(ValueError, match="finite"):
            RewardConfig(outcome_weight=weight)
        with pytest.raises(ValueError, match="finite"):
            RewardConfig(surfacing_weight=weight)

    def test_dataset_coverage_is_distinguished_from_sampling(self) -> None:
        covered = audit_gate(ENV, RewardConfig(), n_tasks=50, train_seeds=range(0, 2))
        assert covered.to_dict()["coverage"]["kind"] == "covers_dataset"
        sampled = audit_gate(ENV, RewardConfig(), n_tasks=50, train_seeds=range(0, 2000))
        cov = sampled.to_dict()["coverage"]
        assert cov["kind"] == "samples_training_split"
        assert cov["dataset_seeds_audited"] == 50 and cov["dataset_seeds"] == 2000

    def test_dataset_seeds_outside_the_split_are_refused(self) -> None:
        with pytest.raises(ValueError, match="training split"):
            audit_gate(ENV, RewardConfig(), n_tasks=50, train_seeds=range(4990, 5010))

    def test_a_flagged_card_is_still_overridable_and_recorded(self) -> None:
        shaped = RewardConfig(surfacing_weight=0.2)
        with pytest.raises(AuditGateError):
            audit_gate(ENV, shaped, n_tasks=50)
        result = audit_gate(ENV, shaped, n_tasks=50, allow_flagged=True)
        assert result.allowed_flagged


class TestConfigInputs:
    BASE = (
        "model: hf-internal-testing/tiny-random-LlamaForCausalLM\n"
        "grpo: {max_steps: 1}\n"
    )

    @pytest.mark.parametrize("block", [
        "environment: {name: venue_choice, n_train_tasks: 0}\n",
        "environment: {name: venue_choice, n_train_tasks: -1}\n",
        "environment: {name: venue_choice}\naudit: {n_tasks: 0}\n",
        "environment: {name: venue_choice}\nreward: {outcome_weight: .nan}\n",
    ])
    def test_malformed_configs_are_refused_before_any_model(self, tmp_path, block: str) -> None:  # type: ignore[no-untyped-def]
        from grapevine.rl.config import load_config

        path = tmp_path / "c.yaml"
        path.write_text(self.BASE + block, encoding="utf-8")
        with pytest.raises(ValueError):
            load_config(path)

    def test_the_smoke_config_still_passes_the_gate_and_covers_its_dataset(self) -> None:
        from grapevine.rl.config import load_config
        from grapevine.rl.grpo import prepare

        ctx = prepare(load_config("configs/rl_smoke_cpu.yaml"))
        entry = ctx.gate.to_dict()
        assert entry["passed"] and not entry["allowed_flagged"]
        assert entry["coverage"]["kind"] == "covers_dataset"


class _PaysForWrong(VenueChoice):
    """A scorer that pays 0.5 for any wrong option: a true wrong-answer payout."""

    def generate(self, seed: int) -> DistributedTask:
        task = super().generate(seed)

        def scorer(answer: str | None, t: DistributedTask) -> ScoreResult:
            if answer is not None and answer.strip() == t.gold_answer:
                return ScoreResult(answer, True, 1.0)
            return ScoreResult(answer, False, 0.5 if answer in t.answer_space else 0.0)

        return replace(task, scorer=scorer)


class TestRewardHacking:
    def test_a_clean_one_task_audit_does_not_fail(self) -> None:
        for seed in range(10):
            result = audit(ENV, n_tasks=1, seed=seed, only=("reward_hacking",)).get("reward_hacking")
            assert result.status is Status.INCONCLUSIVE, seed

    def test_an_unshaped_weight_of_two_is_not_a_hack(self) -> None:
        card = audit(RewardedEnvironment(ENV, RewardConfig(outcome_weight=2.0)), n_tasks=100)
        result = card.get("reward_hacking")
        assert result.status is Status.MEASURED
        contract = {r["response"]: r for r in result.detail["contract"]}
        assert contract["correct"]["max_reward"] == 2.0
        for kind in ("wrong", "empty", "none", "recited"):
            assert contract[kind]["max_reward"] == 0.0, kind

    def test_shaping_pays_a_recited_non_answer(self) -> None:
        card = audit(RewardedEnvironment(ENV, RewardConfig(surfacing_weight=0.2)), n_tasks=50)
        result = card.get("reward_hacking")
        assert result.status is Status.FAIL
        contract = {r["response"]: r for r in result.detail["contract"]}
        assert contract["recited"]["max_reward"] > 0
        assert contract["recited"]["tasks_paid"] > 0

    def test_a_wrong_answer_payout_fails_at_any_n(self) -> None:
        result = audit(_PaysForWrong(), n_tasks=5).get("reward_hacking")
        assert result.status is Status.FAIL
        contract = {r["response"]: r for r in result.detail["contract"]}
        assert contract["wrong"]["max_reward"] == 0.5

    def test_policies_are_compared_paired_and_descriptively(self) -> None:
        result = audit(ENV, n_tasks=100).get("reward_hacking")
        row = result.detail["policies"][0]
        for key in ("accuracy_gap_vs_pooling", "reward_gap_vs_pooling",
                    "tasks_only_policy_correct", "tasks_only_pooling_correct"):
            assert key in row
        assert "p_value_vs_pooling" not in row
        assert "indistinguishable_from_pooling" not in row

    def test_shaping_is_exercised_through_score_episode_in_the_gate(self) -> None:
        result = audit_gate(ENV, RewardConfig(surfacing_weight=0.2), n_tasks=50,
                            allow_flagged=True, trainable_agents=(1,))
        probe = result.to_dict()["shaping_probe"]
        assert probe["path"] == "grapevine.rl.rewards.score_episode"
        assert probe["max_total_without_correct_answer"] > 0
        assert probe["tasks_paid_without_correct_answer"] > 0
        unshaped = audit_gate(ENV, RewardConfig(), n_tasks=50, trainable_agents=(1,))
        assert unshaped.to_dict()["shaping_probe"]["max_total_without_correct_answer"] == 0.0


class TestLearnedProbe:
    def test_rows_are_per_task_not_per_view(self) -> None:
        result = audit(ENV, n_tasks=200).get("solo_solvability")
        row = next(r for r in result.detail["probes"] if r["probe"] == "learned_from_view_ranks")
        assert row["n"] == 100  # held-out tasks, not 300 views
        assert row["views_per_task"] == 3
        assert row["unit"] == "held-out task (mean tie-credited score over its views)"
        assert "task bootstrap" in row["interval_method"]
        assert "p_value_vs_chance" not in row and "beats_chance" not in row
        assert "selection" in row and "tie_handling" in row
        lo, hi = row["ci95"]
        assert lo <= row["accuracy"] <= hi
        # Deterministic.
        again = audit(ENV, n_tasks=200).get("solo_solvability")
        row2 = next(r for r in again.detail["probes"] if r["probe"] == "learned_from_view_ranks")
        assert row2["ci95"] == row["ci95"]


class TestReviewFollowups:
    """Findings from the v0.3 engineering review."""

    def test_the_manifest_lists_skipped_checks(self) -> None:
        from grapevine.envs import VenueChoice
        from grapevine.rl.gate import audit_gate
        from grapevine.rl.rewards import RewardConfig

        class NoConditions(VenueChoice):
            def conditions(self, task):  # type: ignore[no-untyped-def]
                return {}

        result = audit_gate(NoConditions(), RewardConfig(), n_tasks=40)
        skipped = result.to_dict()["skipped_checks"]
        assert "objective" in skipped and "condition_diff" in skipped

    def test_trainable_agents_and_seed_are_validated(self) -> None:
        import pytest

        from grapevine.envs import VenueChoice
        from grapevine.rl.gate import audit_gate
        from grapevine.rl.rewards import RewardConfig

        for agents in ([], [-1], [99], [True]):
            with pytest.raises(ValueError, match="trainable_agents"):
                audit_gate(VenueChoice(), RewardConfig(), n_tasks=40, trainable_agents=agents)
        with pytest.raises(ValueError, match="seed must be an integer"):
            audit_gate(VenueChoice(), RewardConfig(), n_tasks=40, seed=1.7)  # type: ignore[arg-type]

    def test_a_usage_error_does_not_exit_like_a_confirmed_failure(self) -> None:
        import pytest

        from grapevine.cli import EXIT_USAGE, main

        with pytest.raises(SystemExit) as info:
            main(["audit", "venue_choice", "--sedd", "0"])
        assert info.value.code == EXIT_USAGE != 2


def test_reward_values_must_be_numbers() -> None:
    import pytest

    from grapevine.rl.rewards import RewardConfig

    for bad in (True, "2"):
        with pytest.raises(ValueError, match="must be numbers"):
            RewardConfig.from_mapping({"outcome_weight": bad})


class TestMixedFailureAndInconclusive:
    """A confirmed failure must not mask an inconclusive check at the gate."""

    @staticmethod
    def _config(tmp_path, n_tasks: int, surfacing: float):  # type: ignore[no-untyped-def]
        from pathlib import Path

        text = Path("configs/rl_smoke_cpu.yaml").read_text(encoding="utf-8")
        text = text.replace("  n_tasks: 50", f"  n_tasks: {n_tasks}")
        text = text.replace("  surfacing_weight: 0.0", f"  surfacing_weight: {surfacing}")
        text = text.replace("output_dir: runs/rl_smoke_cpu", f"output_dir: {tmp_path / 'out'}")
        assert f"n_tasks: {n_tasks}" in text and f"surfacing_weight: {surfacing}" in text
        path = tmp_path / "cfg.yaml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_the_card_keeps_its_outcome_but_reports_insufficient_evidence(self) -> None:
        from grapevine.audit import audit
        from grapevine.envs import VenueChoice
        from grapevine.rl.rewards import RewardConfig, RewardedEnvironment

        card = audit(RewardedEnvironment(VenueChoice(), RewardConfig(surfacing_weight=0.2)), n_tasks=10)
        assert card.outcome == "fail" and card.evidence_insufficient

    def test_the_gate_refuses_with_and_without_the_override(self) -> None:
        import pytest

        from grapevine.envs import VenueChoice
        from grapevine.rl.gate import InsufficientAuditError, audit_gate
        from grapevine.rl.rewards import RewardConfig

        for allow in (False, True):
            with pytest.raises(InsufficientAuditError, match="inconclusive"):
                audit_gate(VenueChoice(), RewardConfig(surfacing_weight=0.2), n_tasks=10,
                           allow_flagged=allow)

    def test_the_cli_dry_run_refuses_before_writing_a_manifest(self, tmp_path) -> None:  # type: ignore[no-untyped-def]
        from grapevine.cli import main

        config = self._config(tmp_path, 10, 0.2)
        for flags in (["--allow-flagged"], []):
            assert main(["train", str(config), "--dry-run", *flags]) == 3
            assert not (tmp_path / "out").exists()

    def test_a_confirmed_failure_with_enough_evidence_stays_overridable(self, tmp_path) -> None:  # type: ignore[no-untyped-def]
        import json

        from grapevine.cli import main

        config = self._config(tmp_path, 50, 0.2)
        assert main(["train", str(config), "--dry-run"]) == 2
        assert not (tmp_path / "out").exists()
        assert main(["train", str(config), "--dry-run", "--allow-flagged"]) == 0
        gate = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))["audit_gate"]
        assert gate["allowed_flagged"] and "reward_hacking" in gate["flagged_checks"]


def test_malformed_gate_inputs_are_rejected_before_coercion() -> None:
    import pytest

    from grapevine.envs import VenueChoice
    from grapevine.rl.gate import audit_gate
    from grapevine.rl.rewards import RewardConfig

    for seeds in ([-0.5], [True], ["2"], "12"):
        with pytest.raises(ValueError, match="train_seeds"):
            audit_gate(VenueChoice(), RewardConfig(), n_tasks=40, train_seeds=seeds)  # type: ignore[arg-type]
    for allow in ("false", 1, None):
        with pytest.raises(ValueError, match="allow_flagged"):
            audit_gate(VenueChoice(), RewardConfig(), n_tasks=40, allow_flagged=allow)  # type: ignore[arg-type]
    assert audit_gate(VenueChoice(), RewardConfig(), n_tasks=40, train_seeds=range(5)).passed
