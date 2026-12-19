# Grapevine

**Could one agent get the answer without the information we meant it to need?**

A multi-agent benchmark splits facts across agents so that they have to share
them. If one agent can answer alone, a high team score by itself
cannot establish that the agents pooled their information. Grapevine checks for this offline, on a task generator or
on your own saved prompts.

## See it in one command

No API key, no network once installed, under a minute:

```bash
git clone https://github.com/Samarth-Hiremath1/Grapevine.git
cd Grapevine
uv run python -m studies.matched_inputs
```

Expected output, abridged:

```text
1. A failing shortcut (saved v2 prompts, stated no_communication arm)
...
Over 300 distinct role views (100 tasks x 3 agents; ...), that rule, read from prompt text
  alone, is right 300 times, wrong 0, abstains 0. Solo votes cast by the models were
  correct gpt-5.6-luna 2/300, gpt-6-luna 3/300, gpt-4o-mini 37/300; ...
2. A matched-input control (venue_choice, constructed in memory)
...
   agent 0: 492/500 eval tasks give a matched, balanced group (8 excluded)
   agent 1: 493/500 eval tasks give a matched, balanced group (7 excluded)
   agent 2: 495/500 eval tasks give a matched, balanced group (5 excluded)
```

**Part 1** replays the saved prompts of this repository's own pre-registered
eval (`hidden_profile_v2`, objective stated, agents not talking). A rule read
from one agent's prompt text alone — *name the option my notes mention, but not
the most* — is right on 300 of 300 role views. The models' own solo votes were
right 2/300, 3/300 and 37/300 times. The answer was available to one agent;
this does not show that any model used the rule.

**Part 2** shows a control under which such a shortcut cannot help. For each
`venue_choice` eval task and each agent, it builds four versions of the task in
which that agent's prompt is byte-identical and each option is the right answer
in exactly one. That works for 492, 493 and 495 of 500 tasks for agents 0, 1
and 2; the rest are listed with a reason in
[`studies/matched_inputs/results.json`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/studies/matched_inputs/results.json).

## Check your own data

From the installed package (`pip install` from a clone, or a built wheel):

```python
from grapevine import MatchedVariant, check_matched_inputs

seen = "You are agent 0 of 3.\nOptions: Halloran, Yardley\nYour notes: Halloran has a hall."
ok = check_matched_inputs("agent 0", [
    MatchedVariant("world-a", seen, label="Halloran"),  # hidden notes favour Halloran
    MatchedVariant("world-b", seen, label="Yardley"),   # hidden notes favour Yardley
], answer_set=["Halloran", "Yardley"])
print(ok.status, ok.accuracy_bound)

leak = check_matched_inputs("agent 0", [
    MatchedVariant("world-a", seen + "\nHint: Halloran", label="Halloran"),
    MatchedVariant("world-b", seen + "\nHint: Yardley", label="Yardley"),
], answer_set=["Halloran", "Yardley"])
print(leak.status, leak.failure_example["offset"])
```

prints

```text
matched 0.5
changed_visible_input 88
```

Pass, as `visible`, everything the agent actually receives (system prompt,
user prompt, tool output), one variant per world you built. The second group
fails because the agent's own text differs between worlds, at byte 88; the
result carries excerpts of both sides.

## Audit a task generator

```bash
uv run grapevine audit venue_choice --n 500          # exit 0: no confirmed failure
uv run grapevine audit hidden_profile_v2 --n 200     # exit 2: FAILED: solo_solvability, shortcuts
uv run grapevine audit venue_choice --n 10           # exit 3: too few tasks; authorises nothing
```

Several checks assume the answer is the option with the most supporting facts
once everything is pooled; for any other kind of task, use
`check_matched_inputs` on your own prompts. The battery and what each check can
and cannot see are in
[`docs/audit-battery.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/audit-battery.md).
Your own generator plugs in through the protocol in
[`docs/writing-an-environment.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/writing-an-environment.md).

## The limit

Choose one of *k* variants uniformly at random, where one decision maker's
input is byte-identical in all of them and each answer is right in exactly one.
Any policy restricted to that input, answering from the declared answers, has
expected accuracy at most 1/*k*, because its probabilities over those answers
sum to at most one; a scorer that also credits an undeclared output voids it. That
is all a matched group shows. It says nothing about the original task
distribution, a team vote, persistent state, tools that reveal hidden state, or
whether an agent actually uses its messages. A passing audit means no check
confirmed a failure at the sample size audited; it is not a guarantee against
shortcuts.

## Read more

- [Can one agent solve my multi-agent benchmark?](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/notes/can-one-agent-solve-it.md)
  — a short technical note on the two examples above and two tasks from an
  external benchmark, SILO-BENCH. In its shipped Distributed Vote files, an
  agent's own votes already name the overall winner for 187 of 187 agents; that
  describes the input files, not any model.
- [`studies/underspecification/`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/studies/underspecification/README.md)
  — the v0 study, its headline result, and how an audit showed that result was
  wrong.
- [`studies/v2_eval/`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/studies/v2_eval/README.md)
  — the pre-registered v0.2 eval, read model by model.
- [`docs/audit.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/audit.md)
  and [`docs/decisions.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/decisions.md)
  — every finding against this repository's own work, and every judgement call.

**GRPO integration, smoke-tested. No training results in this release.**
Training refuses to start on an environment its audit flags or cannot clear;
see [`docs/rl.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/rl.md).

## Develop

Python 3.11, 3.12 or 3.13, with [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked --extra dev
uv run pytest -q
uv run ruff check grapevine tests studies examples
uv run mypy
```

None of this needs an API key. The package is prepared for PyPI as
`grapevine-mas` (import name `grapevine`) and is not published. Contributing
and release steps are in
[`CONTRIBUTING.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/CONTRIBUTING.md).

## How this was made

The code, the audits and the write-ups were produced largely with an AI coding
assistant (Claude, in Claude Code) at the author's direction. The reviews under
`docs/` were run by AI model instances, or do not record who wrote them; none
is independent human validation.

## Citation

To cite Grapevine itself, see [`CITATION.cff`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/CITATION.cff).
Other works, each checked against its source, are in
[`docs/related-work.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/related-work.md).
The hidden-profile effect behind these tasks is from Stasser, G., & Titus, W.
(1985), Pooling of unshared information in group decision making: Biased
information sampling during discussion, *Journal of Personality and Social
Psychology*, 48(6), 1467–1478, doi:10.1037/0022-3514.48.6.1467.

## License

Apache License, Version 2.0. See [LICENSE](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/LICENSE)
and [NOTICE](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/NOTICE).
