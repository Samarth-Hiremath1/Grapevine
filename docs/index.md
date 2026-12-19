# Grapevine

**Could one agent get the answer without the information we meant it to need?**

A multi-agent benchmark splits facts across agents so that they have to share
them. If one agent can answer alone, a high team score by itself
cannot establish that the agents pooled their information. Grapevine checks for this offline, with no API key, in two
ways:

- `check_matched_inputs` checks variants of your own saved prompts: one
  agent's input byte-identical, the correct answer different
  ([API](api.md#matched-variants)).
- `grapevine audit <env>` runs fourteen checks over a task generator and writes
  a Validity Card ([the battery](audit-battery.md)).

```bash
grapevine audit venue_choice
```

The technical note, [Can one agent solve my multi-agent
benchmark?](notes/can-one-agent-solve-it.md), works through a failing example
and a matched control.

## Why it exists

This repository's first result was wrong. A coordination failure that survived
full information sharing turned out to be objective underspecification: no
prompt told the models what they were scored on. With the question and the
scoring rule stated, the communicating teams matched a single agent given every
fact. The audit that found it is [the v0 case study](audit.md).

The battery was then built from that audit, and it found something the hand
audit had missed. Its first pre-registered eval then found something the
battery had missed: [A2](audit.md#a2-a1-was-closed-for-name-counts-only-and-a-model-found-the-rest).
Both are in the record, with the numbers that went with them.

## What is in this release

| | Status |
|---|---|
| `grapevine audit` and the Validity Card | Tested against planted flaws; has [known gaps](audit-battery.md#known-gaps) |
| `venue_choice` | The supported environment; passes, with a measured single-view advantage |
| `hidden_profile_v2` | A documented flawed case study; fails `solo_solvability`, found by its own eval, and `shortcuts` |
| `grapevine.rl` (TRL GRPO) | **GRPO integration, smoke-tested; no training results in this release.** |
| The v0 case study | Audited and reproducible from committed runs |
| A pre-registered eval on `hidden_profile_v2` | Run once, $1.28; [read against its pre-registration](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/studies/v2_eval/README.md) |

Results from the v0 study are on GitHub:
[`docs/results.md`](https://github.com/Samarth-Hiremath1/Grapevine/blob/main/docs/results.md).
