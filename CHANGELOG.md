# Changelog

All notable changes to this project. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[semantic versioning](https://semver.org/spec/v2.0.0.html) for everything in
`grapevine.__all__`.

## [0.3.0] — unreleased

Prepared on `release-prep/v0.3`. Not tagged and not published. `0.2.0` was
merged to `main` but never tagged or published.

### Added

- `check_matched_inputs`, `MatchedVariant`, `MatchedInputResult`
  (`grapevine.matched`): check caller-supplied matched variants -- one role,
  byte-identical visible input, different correct answers -- without
  implementing the environment protocol. Distinguishes incomplete
  construction, wrong oracle, changed visible input and an unbalanced answer
  set, and reports the accuracy bound the construction earns.
- `answer_disclosure`, a fourteenth audit check: fails when an opening input
  has a line of the form `<label>: <option>` (for example `Answer: X`) naming
  the gold option. Paraphrases, dash or tag forms and mid-line labels are not
  detected. It reads the declared conditions and the
  messages `grapevine.rl` actually builds.
- `grapevine.audit.inputs_digest`; cards record a digest of the audit settings
  and rendered inputs. It detects drift and is not evidence of correctness.
- `ValidityCard.outcome` (`fail`, `insufficient`, `no_failure`) and
  `ValidityCard.coverage` (`full`, `partial`); `grapevine audit` exits 3 on
  insufficient evidence.
- `audit_gate(..., train_seeds=, trainable_agents=)`, `InsufficientAuditError`
  and `shaping_probe`; the manifest records whether the audit covered the
  run's dataset or sampled the training split, and what `score_episode` pays
  without a correct answer.
- `python -m studies.matched_inputs`: a text-only replay of a private-name
  shortcut on the saved v2 prompts, and constructed matched controls on
  `venue_choice`. `studies/matched_inputs/silo.py` applies the helper to a
  local, pinned SILO-BENCH checkout.
- `python -m studies.v2_eval.analyze --check`, run in CI.
- Four order probes (the option named first or last, in the private or shared
  notes) in `solo_solvability` and `shortcuts`. Sorting each agent's notes
  gold-first used to leave every status unchanged (`docs/audit.md`, A4).
- `studies/matched_inputs/silo_vote.py`: SILO-BENCH I-03 (Distributed Vote),
  whose six shipped files can be answered from any one shard, and matched
  variants of them that cannot.

### Breaking

- `grapevine` usage errors (an unknown flag, a missing argument) exit 64, not
  argparse's 2, which now means only a confirmed audit failure or a refused
  training run. Scripts that relied on 2 for a usage error need updating.
- Validity Card schema `grapevine.validity_card/2` (below); readers of `/1`
  cards need the new fields.
- `check_matched_inputs` reports a string `answer_set`, non-string ids, a
  `visible` that is not `str` or `bytes`, and a scorer returning a non-boolean
  as construction or oracle errors instead of coercing them. It no longer
  refuses a variant id that appears in identical visible text, which carries
  no information.
- `RewardConfig.from_mapping` rejects text and boolean values; `audit_gate`
  validates `trainable_agents`, `seed`, `train_seeds` (integers only, no
  coercion) and `allow_flagged` (a bool).
- The training gate refuses whenever a check is inconclusive or nothing ran,
  even when another check also failed and `allow_flagged` is set. Before this,
  a failure hid the inconclusive check and `--allow-flagged` trained on it. New
  `ValidityCard.evidence_insufficient`; `outcome` and CLI exit codes for
  ordinary audits are unchanged.

### Changed

- Gate manifests list `skipped_checks`.
- Validity Card schema `grapevine.validity_card/2`: adds `alpha`,
  `selected_checks`, `outcome`, `coverage` and `inputs`. Committed cards were
  regenerated; no status changed (`docs/decisions.md`, 2026-12-17).
- `objective` and `condition_diff` run on every audited task, not the first
  (`docs/audit.md`, A3).
- `reward_hacking` tests the reward contract directly and compares teams with
  pooling paired by task and descriptively; it no longer reads equivalence into
  a non-significant test, and a raw reward scale is not a finding.
- More probes share each corrected threshold, so every "beats chance" test is
  slightly less sensitive (`docs/audit-battery.md`). `hidden_profile_v2`, which
  already failed, now also fails `shortcuts`. Cards regenerated.
- Documents that cite the v0.2 review, and the v0 audit, say they were written by
  an AI model.
- The learned single-view probe scores each held-out task once and reports a
  task-bootstrap interval with no significance test.
- `audit()` and the CLI reject an empty or unknown `only`, a non-finite or
  out-of-range `alpha`, and an empty batch; unselected checks no longer run.
- `audit_gate` refuses non-positive counts, audited or dataset seeds outside
  the training split, and inconclusive audits (not overridable);
  `RewardConfig` refuses non-finite weights; `load_config` refuses
  non-positive counts.
- `studies/v2_eval/analyze.py` refuses rows that do not form the pre-registered
  grid; the scoring rule is unchanged and the committed results recompute
  byte for byte.
- Licensed under Apache-2.0, with a NOTICE file in both distributions. Earlier
  MIT-licensed snapshots are unchanged.
- The README leads with the question, a key-free demo, a snippet for checking
  your own data and the limit of what it shows. The v0 and v0.2 narratives
  moved, unchanged, to `studies/underspecification/README.md` and
  `studies/v2_eval/README.md`.
- New technical note, `docs/notes/can-one-agent-solve-it.md`; every number in
  it is registered in `docs/claims.yaml`.
- The Stasser & Titus (1985) citation is verified (`docs/related-work.md`);
  Goyal et al. (2017) and SILO-BENCH added.
- `launch/release-checklist.md` describes the v0.3.0 steps; `CLAUDE.md` rule 10
  names the current branch.

## [0.2.0] — merged, never tagged or published

Prepared on the `v0.2` branch. Not tagged and not published.

### Added

- `grapevine audit`: an offline validity battery of thirteen checks that writes
  a Validity Card, tested against planted-flaw fixtures it must catch and a
  clean control it must pass. Exit code 2 when a
  check fails.
- The environment protocol: `Environment`, `DistributedTask`, `AgentView`,
  `InfoUnit`, `Objective`, `Condition`, `SeedSplit`, `ScoreResult`, `Scorer`,
  `exact_match`, `support_total`.
- `venue_choice`, the default and supported environment: it passes its audit
  with a measured single-view advantage, and the eval and RL entry points use it
  without `--allow-flagged`. It is the environment from
  `examples/02_write_an_environment.py`, promoted unchanged; a test keeps the
  two identical.
- `hidden_profile_v2`, with a committed Validity Card: a documented flawed case
  study, failing `solo_solvability`; see "Found by the eval" below.
- `grapevine.rl`: TRL GRPO integration with an audit gate, frozen partners and
  a protocol-native rollout. **Smoke-tested; no training results in this
  release.** `grapevine train`, with `--dry-run` and `--allow-flagged`.
- `grapevine eval` on held-out seeds.
- A pre-registered eval of three models on `hidden_profile_v2`
  (`studies/v2_eval/`), its runs, and its analysis.
- `grapevine verify-claims` and `docs/claims.yaml`: every registered number in
  the documentation is re-derived from a committed run or a deterministic
  computation, and must appear verbatim where it is claimed. A claim can also
  assert values its wording implies but does not print (`expect`).
- Examples under `examples/`, each executed by the test suite.
- A documentation site (MkDocs, built with `--strict`).
- Packaging as `grapevine-mas`, typed (`py.typed`), tested on Python 3.11–3.13.

### Found by the eval

- The battery had no probe that applies the scoring rule to one agent's private
  facts alone. `hidden_profile_v2` passed without it and fails with it. Added
  as a fourth `solo_solvability` probe; recorded as A2 in `docs/audit.md`. The
  RL gate now refuses `hidden_profile_v2` unless `--allow-flagged` is passed.

### Fixed

- `minimality` reported the size of its 10-entry sample as the total count of
  redundant units. Found by the external review (`docs/review-v0.2.md`, M3).

### Found by the review, and fixed

- **Names-only and shared-block shortcuts.** `solo_solvability` gains
  `named_not_most_named_privately`, `least_shared_support` and a cross-validated
  learned probe over within-view feature ranks. The control's two earlier
  layouts are kept as negative controls and fail.
- **Partial answer leaks.** `leak` is zero-tolerance: one leaking task fails.
- **Tie-break noise.** Probes score a k-way tie containing the gold option as
  1/k, with an exact null distribution, instead of drawing one at random.
- **Every card reports `minimum_detectable_accuracy`**, the smallest single-view
  advantage the audit would usually see at its sample size.
- The clean control and the example are rebuilt so that no name count in any
  block is informative and gold wins by exactly one fact.
- `studies/battery_calibration/` now measures missed defects as well as false
  alarms. Response to every finding: `docs/review-v0.2-response.md`.

### Validity Card statuses

- Two new statuses: `measured` (a partial-information advantage quantified, no
  failure confirmed) and `inconclusive` (too little evidence). Neither stops a
  card passing. The verdict order is pass, measured, warn, inconclusive, fail.
- `solo_solvability` fails only on a reliable solo shortcut -- a probe that
  commits on at least 20 tasks and is never wrong -- and otherwise reports the
  single-agent accuracy from a held-out learned probe, chance, advantage, a 95%
  interval, the share of the pooling gain, and the audit's power. `reward_hacking`
  fails only when a non-pooling team matches pooling or the reward pays beyond
  correctness. The strict zero-information test is kept as a labelled diagnostic.
- A feature-level twin test reports, per agent, how many views have a twin with
  the same evidence pattern and a different answer. It does not show that full
  observations are indistinguishable.
- Specification: `docs/validity-card.md`, including the assumptions under which
  zero single-view information is impossible.

### Corrected

- The 40 surfacing labels behind the v0 metric's precision and recall are model
  labels, not hand labels; established from the session that made them
  (`docs/audit_surfacing_labels.md`).

### Changed

- The v0 experiment moved to `studies/underspecification/`, behind one
  reproduce command, with its prompts frozen by digest.
- Per-call logging now records the finish reason and hidden reasoning tokens,
  and a truncated call is a named failure.

### Removed

- `grapevine.train` and `grapevine.diagnostics`, replaced by `grapevine.rl` and
  the audit. The `diagnose` command.
- `split_evidence` from the runnable registry: it leaks the answer. Kept as a
  worked negative example.

### Deprecated

- `Env` and `Task`, the pre-protocol interface, kept for one release because the
  committed v0 runs load through it.

## [0.1.0] — tagged 2026-11-18, not published to PyPI

The audited v0 case study: a coordination failure that turned out to be
objective underspecification. Proposed as a tag on `main`; see
`launch/pr-v0.1.0.md`.
