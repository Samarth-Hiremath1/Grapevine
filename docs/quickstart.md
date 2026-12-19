# Quickstart

## Install

The package is prepared for PyPI as `grapevine-mas`; the import name is
`grapevine`. It is **not published yet**. Until it is, install from a clone:

```bash
git clone https://github.com/Samarth-Hiremath1/Grapevine.git
cd Grapevine
uv sync --extra dev          # or: pip install -e ".[dev]"
```

Python 3.11, 3.12 and 3.13 are tested. The `rl` extra adds TRL, PEFT and torch,
and is only needed for `grapevine train`.

## Audit an environment

```bash
grapevine envs                               # what is bundled
grapevine audit venue_choice                 # the supported environment, card to stdout
grapevine audit venue_choice --out cards/
grapevine audit hidden_profile_v2            # a documented flawed case study
```

The exit code is 0 when no check confirmed a failure, 2 when one did, and 3
when the evidence is insufficient (too few tasks, or a check inconclusive); a
usage error exits 64. So
an audit can gate CI. `venue_choice` exits 0 with a measured single-view advantage;
`hidden_profile_v2` exits 2, a reliable solo shortcut
(see [A2](audit.md#a2-a1-was-closed-for-name-counts-only-and-a-model-found-the-rest)).

From Python:

```python
from grapevine import audit, get_environment

env = get_environment("venue_choice")
card = audit(env, n_tasks=200, seed=env.seed_split().eval.start)
print(card.verdict, card.flagged_checks)
print(card.to_markdown())
```

## Read a card

Each check is `pass`, `warn`, `fail` or `skipped`, with a one-line summary and
the evidence behind it. A card passes when no check failed; warnings do not stop
it, and neither do `measured` (an advantage quantified, no failure confirmed) or
`inconclusive` (too little evidence). A pass is never a guarantee against
shortcuts; [the Validity Card](validity-card.md) says exactly what one can and
cannot establish.

## Check your own prompts

You do not need an environment class. Pass one agent's exact input in two or
more versions of a task, with the correct answer of each, to
[`check_matched_inputs`](api.md#matched-variants):

```python
from grapevine import MatchedVariant, check_matched_inputs

seen = "Options: A, B\nYour note: A has a hall."   # everything the agent receives
result = check_matched_inputs("agent 0", [
    MatchedVariant("world 1", seen, label="A"),    # the other agents' notes favour A
    MatchedVariant("world 2", seen, label="B"),    # the other agents' notes favour B
], answer_set=["A", "B"])
print(result.status, result.accuracy_bound)        # matched 0.5
```

`matched` means an agent that sees only this input is right at most half the
time over these two versions. It says nothing about your original tasks, or
about whether agents communicate.

## Next

- [Write an environment](writing-an-environment.md) and audit it.
- Run the examples: `python examples/02_write_an_environment.py`.
- [Train with GRPO](rl.md), behind the audit gate.
