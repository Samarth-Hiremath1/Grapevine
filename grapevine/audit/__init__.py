"""``grapevine audit``: does this environment measure coordination, or something else?

An audit runs a battery of model-free checks over a batch of generated tasks and
emits a :class:`~grapevine.audit.card.ValidityCard`. It needs no API key, no
network and no GPU, and it runs in under a second on a few hundred tasks.

Example:
    >>> from grapevine.audit import audit
    >>> from grapevine.envs import get_environment
    >>> card = audit(get_environment("hidden_profile"), n_tasks=50)
    >>> card.verdict
    <Status.FAIL: 'fail'>
    >>> card.flagged_checks
    ('solo_solvability', 'shortcuts', 'objective')

The battery is calibrated, not merely asserted: ``tests/fixtures/flawed_envs/``
holds environments with exactly one planted defect each plus a clean control,
and CI requires every planted flaw to be flagged and the control to pass. It is
also required to rediscover the findings of this repository's own v0 audit
(``docs/audit.md``), by finding number.

That shows it catches the flaws its author thought to plant. It does not show
there are no others: see "Known gaps" in ``docs/audit-battery.md``.
"""

from __future__ import annotations

import hashlib
import json
import math

from grapevine.audit.card import CheckResult, Status, ValidityCard
from grapevine.audit.checks import (
    CHECKS,
    CheckContext,
    exposed_inputs,
    run_checks,
    validate_selection,
)
from grapevine.protocol import DistributedTask, Environment

__all__ = [
    "CHECKS",
    "CHECK_IDS",
    "CheckContext",
    "CheckResult",
    "Status",
    "ValidityCard",
    "audit",
    "check_ids",
    "inputs_digest",
    "run_checks",
]


#: Check ids in card order. Each check function is named ``check_<id>``, and a
#: test asserts the result it returns carries the matching ``check_id``, so this
#: cannot drift from the registry.
CHECK_IDS: tuple[str, ...] = tuple(fn.__name__.removeprefix("check_") for fn in CHECKS)


def check_ids() -> tuple[str, ...]:
    """The ids of every registered check, in card order.

    Useful for ``--only`` on the command line, and for reading which checks the
    training entry point's audit gate refused on.
    """
    return CHECK_IDS


def inputs_digest(
    env: Environment,
    tasks: tuple[DistributedTask, ...],
    *,
    n_tasks: int,
    seed: int,
    alpha: float,
    only: tuple[str, ...] | None,
) -> str:
    """A stable, unambiguous SHA-256 over the audit's settings and rendered inputs.

    Each record is one JSON array on its own line, so no two different inputs
    encode the same way: settings first, then per task its id and every
    ``(path, name, index, text)`` from :func:`~grapevine.audit.checks.exposed_inputs`.
    It detects drift in the settings and the rendered prompts between two
    audits. It does not cover gold answers, answer spaces or scorers, so a
    change to those alone leaves it unchanged. It is not evidence that the
    inputs are correct, and the prompts themselves are never stored.

    Returns:
        The hex digest.
    """
    h = hashlib.sha256()

    def put(record: object) -> None:
        h.update(json.dumps(record, ensure_ascii=False, sort_keys=True, default=str).encode())
        h.update(b"\n")

    put(["grapevine.audit_inputs/1", env.name, env.version, dict(env.config_summary()),
         n_tasks, seed, repr(float(alpha)), None if only is None else list(only)])
    for task in tasks:
        put(["task", task.task_id])
        for row in exposed_inputs(env, task)[1]:
            put(list(row))
    return h.hexdigest()


def audit(
    env: Environment,
    *,
    n_tasks: int = 200,
    seed: int = 0,
    alpha: float = 0.05,
    only: tuple[str, ...] | None = None,
) -> ValidityCard:
    """Audit an environment and return its Validity Card.

    Args:
        env: The environment to audit. Only :meth:`Environment.generate` is
            required; checks that need more report ``skipped``.
        n_tasks: How many tasks to generate. The default of 200 matches the v0
            study's N and gives the binomial tests enough power to separate a
            shortcut from chance.
        seed: Base seed. Consecutive seeds are used.
        alpha: Significance level for the "beats chance" tests, in (0, 1).
        only: Restrict to these check ids; only those run. The card then records
            the selection and reports partial coverage.

    Returns:
        A :class:`~grapevine.audit.card.ValidityCard`.

    Raises:
        ValueError: If ``n_tasks`` is not positive, ``alpha`` is not a finite
            number in (0, 1), ``only`` is empty or names an unknown check, or the
            environment generates no tasks.
    """
    if isinstance(n_tasks, bool) or not isinstance(n_tasks, int) or n_tasks < 1:
        raise ValueError(f"n_tasks must be at least 1, got {n_tasks!r}")
    if not (isinstance(alpha, int | float) and math.isfinite(alpha) and 0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be a finite number strictly between 0 and 1, got {alpha!r}")
    selected = validate_selection(only)

    from grapevine import __version__

    tasks = tuple(env.generate_batch(n_tasks, seed))
    if not tasks:
        raise ValueError(f"{env.name} generated no tasks for n_tasks={n_tasks}, seed={seed}")
    ctx = CheckContext(env=env, tasks=tasks, seed=seed, alpha=alpha, rng_seed=seed)
    results = run_checks(ctx, only=selected)
    return ValidityCard(
        environment=env.name,
        version=env.version,
        config=dict(env.config_summary()),
        n_tasks=len(tasks),
        seed=seed,
        results=tuple(results),
        grapevine_version=__version__,
        alpha=float(alpha),
        selected_checks=selected,
        inputs_digest=inputs_digest(
            env, tasks, n_tasks=len(tasks), seed=seed, alpha=alpha, only=selected
        ),
    )
