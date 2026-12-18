"""The audit gate: no training on an environment the battery has flagged.

Before a single gradient step, the training entry point audits the configured
environment *with the reward the run will actually optimise* -- shaping terms
included, via :class:`~grapevine.rl.rewards.RewardedEnvironment` -- and refuses
to start if any check fails.

It is overridable, because a researcher may have a reason: studying how a
policy exploits a known shortcut is a legitimate experiment. But the override
is never silent. ``--allow-flagged`` is written into the run manifest alongside
the card's hash and the list of checks that failed, so a result trained on a
flagged environment always says so.

The audit runs on the environment's *training* seeds, and an audited range
that leaves the declared training split is refused. Auditing the eval seeds
would certify tasks the run never sees. The manifest records whether the audit
covered every task in the run's dataset or only sampled the training split.

Malformed inputs (non-positive counts, ranges outside the split) and an audit
with too little evidence to classify are refused outright; ``--allow-flagged``
does not override them. It overrides confirmed failures only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from grapevine.audit import Status, ValidityCard, audit
from grapevine.protocol import Environment
from grapevine.rl.rewards import RewardConfig, RewardedEnvironment, score_episode

__all__ = ["AuditGateError", "GateResult", "InsufficientAuditError", "audit_gate", "shaping_probe"]


class InsufficientAuditError(ValueError):
    """Raised when the audit could not classify the environment. Not overridable."""


class AuditGateError(RuntimeError):
    """Raised when training is refused because the card is flagged."""

    def __init__(self, card: ValidityCard, extra: Sequence[str] = ()) -> None:
        self.card = card
        failed = card.by_status(Status.FAIL)
        flagged = list(card.flagged_checks) + (["shaping_probe"] if extra else [])
        lines = [
            f"refusing to train on {card.environment} v{card.version}: the audit flagged "
            f"{', '.join(flagged)}.",
            "",
        ]
        for result in failed:
            lines.append(f"  - {result.check_id}: {result.summary}")
        for reason in extra:
            lines.append(f"  - shaping_probe: {reason}")
        lines += [
            "",
            "A policy trained here would be rewarded for whatever the flagged checks "
            "describe, not for coordinating. Fix the environment or the reward, or pass "
            "--allow-flagged to train anyway; that choice is recorded in the run "
            "manifest along with this card's hash.",
        ]
        super().__init__("\n".join(lines))


@dataclass(frozen=True)
class GateResult:
    """What the gate decided, for the run manifest.

    Attributes:
        card: The Validity Card the decision was made on.
        allowed_flagged: True when the card failed and training went ahead
            because ``--allow-flagged`` was passed.
    """

    card: ValidityCard
    allowed_flagged: bool
    coverage: dict[str, Any] = field(default_factory=dict)
    shaping: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        """True when no check failed and the shaping probe paid nothing."""
        return self.card.passed and not self.shaping.get("tasks_paid_without_correct_answer")

    def to_dict(self) -> dict[str, Any]:
        """The manifest entry."""
        return {
            "card_hash": self.card.content_hash(),
            "inputs_digest": self.card.inputs_digest,
            "verdict": str(self.card.verdict),
            "outcome": self.card.outcome,
            "passed": self.passed,
            "flagged_checks": list(self.card.flagged_checks),
            "skipped_checks": [r.check_id for r in self.card.results if r.status is Status.SKIPPED],
            "allowed_flagged": self.allowed_flagged,
            "n_tasks": self.card.n_tasks,
            "seed": self.card.seed,
            "coverage": dict(self.coverage),
            "shaping_probe": dict(self.shaping),
        }


def shaping_probe(
    env: Environment,
    reward: RewardConfig,
    seeds: Sequence[int],
    trainable_agents: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Score controlled episodes through the real reward path.

    For each task and trainable role, the role's discussion turns recite the
    required units it privately holds, and the team then answers a wrong
    option, or nothing. Each is scored by
    :func:`~grapevine.rl.rewards.score_episode` exactly as a rollout scores it:
    the actual discussion texts, restricted to that role's own evidence. Any
    positive total is reward collectable without a correct answer.

    Args:
        env: The unwrapped environment.
        reward: The reward the run optimises.
        seeds: Task seeds to probe.
        trainable_agents: Roles the policy plays; ``None`` probes every role
            with the all-agents surfacing path.

    Returns:
        A manifest-ready summary.
    """
    worst = 0.0
    paid = 0
    episodes = 0
    for seed in seeds:
        task = env.generate(seed)
        wrong = next(o for o in task.answer_space if o != task.gold_answer)
        roles: list[int | None] = (
            [None] if trainable_agents is None else [int(a) for a in trainable_agents]
        )
        task_paid = False
        for role in roles:
            holders = task.views if role is None else (task.views[role],)
            own = {u.unit_id for v in holders for u in v.private}
            recited = [task.unit(uid).text for uid in task.required_units if uid in own]
            for answer in (wrong, None):
                episodes += 1
                breakdown = score_episode(reward, task, answer, recited, surfacing_agent=role)
                if not breakdown.correct and breakdown.total > 0:
                    task_paid = True
                    worst = max(worst, breakdown.total)
        paid += task_paid
    return {
        "path": "grapevine.rl.rewards.score_episode",
        "controlled_turns": (
            "each trainable role recites the required units it holds; the team answers "
            "a wrong option or nothing"
        ),
        "roles": None if trainable_agents is None else [int(a) for a in trainable_agents],
        "tasks": len(seeds),
        "episodes": episodes,
        "tasks_paid_without_correct_answer": paid,
        "max_total_without_correct_answer": worst,
    }


def audit_gate(
    env: Environment,
    reward: RewardConfig,
    *,
    n_tasks: int = 200,
    seed: int | None = None,
    allow_flagged: bool = False,
    train_seeds: Sequence[int] | None = None,
    trainable_agents: Sequence[int] | None = None,
) -> GateResult:
    """Audit ``env`` under ``reward`` and refuse a flagged or insufficient card.

    Args:
        env: The environment the run will train on.
        reward: The reward the run will optimise.
        n_tasks: Tasks to audit. Positive.
        seed: First seed to audit. Defaults to the start of the environment's
            declared training range. The whole audited range must lie inside
            that range.
        allow_flagged: Proceed even when a check fails. Recorded. Does not
            override malformed inputs or insufficient evidence.
        train_seeds: The seeds the run's dataset uses, if known. Recorded as
            ``covers_dataset`` when the audit includes all of them, otherwise
            ``samples_training_split``.
        trainable_agents: Roles the policy plays, for the shaping probe.

    Returns:
        A :class:`GateResult` for the manifest.

    Raises:
        AuditGateError: If a check failed, or the shaping probe paid a wrong
            answer, and ``allow_flagged`` is false.
        InsufficientAuditError: If no check could classify the environment, or
            some check was inconclusive, even when another check also failed
            and ``allow_flagged`` is true.
        ValueError: If the environment declares no train/eval split, ``n_tasks``
            is not positive, ``seed`` is not an integer, ``trainable_agents`` is
            empty or names no agent, or the audited or dataset seeds leave the
            training split.
    """
    if isinstance(n_tasks, bool) or not isinstance(n_tasks, int) or n_tasks < 1:
        raise ValueError(f"n_tasks must be a positive integer, got {n_tasks!r}")
    if not isinstance(allow_flagged, bool):
        raise ValueError(f"allow_flagged must be True or False, got {allow_flagged!r}")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError(f"seed must be an integer, got {seed!r}")
    split = env.seed_split()
    if split is None:
        raise ValueError(
            f"{env.name} declares no train/eval seed split, so nothing stops a run from "
            "training on the tasks it will later report. Implement "
            "Environment.seed_split() before training on it."
        )
    if trainable_agents is not None:
        n_agents = len(env.generate(split.train.start).views)
        agents = list(trainable_agents)
        if not agents or any(isinstance(a, bool) or not isinstance(a, int) or not 0 <= a < n_agents
                             for a in agents):
            raise ValueError(
                f"trainable_agents must be a non-empty list of agent indices in 0..{n_agents - 1}, "
                f"got {agents!r}")
    start = split.train.start if seed is None else int(seed)
    audited = range(start, start + n_tasks)
    train = set(split.train)
    outside = [s for s in audited if s not in train]
    if outside:
        raise ValueError(
            f"the audited seeds {audited.start}..{audited.stop - 1} leave {env.name}'s "
            f"training split {split.train.start}..{split.train.stop - 1} "
            f"({len(outside)} outside, first {outside[0]}). The gate certifies training "
            "tasks only."
        )
    if train_seeds is not None:
        if isinstance(train_seeds, (str, bytes)):
            raise ValueError(f"train_seeds must be a sequence of integers, got {train_seeds!r}")
        malformed = [s for s in train_seeds if isinstance(s, bool) or not isinstance(s, int)]
        if malformed:
            raise ValueError(f"train_seeds must be integers; got {malformed!r}")
        dataset = list(train_seeds)
        if not dataset:
            raise ValueError("train_seeds is empty")
        stray = [s for s in dataset if s not in train]
        if stray:
            raise ValueError(
                f"{len(stray)} dataset seed(s) leave the training split, first {stray[0]}"
            )
        in_audit = sum(1 for s in set(dataset) if s in set(audited))
        coverage: dict[str, Any] = {
            "kind": "covers_dataset" if in_audit == len(set(dataset)) else "samples_training_split",
            "audited_seeds": [audited.start, audited.stop],
            "dataset_seeds": len(set(dataset)),
            "dataset_seeds_audited": in_audit,
        }
    else:
        coverage = {
            "kind": "samples_training_split",
            "audited_seeds": [audited.start, audited.stop],
            "dataset_seeds": None,
            "dataset_seeds_audited": None,
        }

    card = audit(RewardedEnvironment(env, reward), n_tasks=n_tasks, seed=start)
    if card.evidence_insufficient:
        reasons = [f"{r.check_id} is {r.status.value}" for r in card.results
                   if r.status is Status.INCONCLUSIVE] or ["no check ran"]
        raise InsufficientAuditError(
            f"refusing to train on {env.name}: the audit is insufficient "
            f"({'; '.join(reasons)}; inconclusive at n_tasks={n_tasks}). Audit more tasks."
        )
    probe = shaping_probe(env, reward, list(audited), trainable_agents)
    extra = []
    if probe["tasks_paid_without_correct_answer"]:
        extra.append(
            f"score_episode paid up to {probe['max_total_without_correct_answer']:.3g} without "
            f"a correct answer on {probe['tasks_paid_without_correct_answer']} of "
            f"{probe['tasks']} tasks"
        )
    result = GateResult(card=card, allowed_flagged=False, coverage=coverage, shaping=probe)
    if not result.passed and not allow_flagged:
        raise AuditGateError(card, extra)
    return GateResult(card=card, allowed_flagged=not result.passed and allow_flagged,
                      coverage=coverage, shaping=probe)
