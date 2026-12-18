# Review of v0.3, before release

*2026-12-17.* Three independent reviews of `release-prep/v0.3` were run before
the PR: a skeptical ML researcher, a senior research engineer, and an
open-source maintainer reading the repository for the first time. Each was an
AI model instance (Claude) given fresh context, the repository, and a brief to
disprove the public claims with executable evidence; none was a person. Their
findings and what was done about each are below. Scratch scripts were not
committed.

## Fixed

| Finding | Severity | Change |
|---|---|---|
| CI treated exit 2 as an expected audit failure, but argparse also exits 2 on a mistyped flag, so a renamed flag would pass the step | significant | Usage errors exit 64 |
| The training gate passed cards with skipped checks and did not record them | significant | `skipped_checks` in the gate manifest |
| README called the matched control one that "rules such a shortcut out" for a different environment | significant | Reworded: a control under which such a shortcut cannot help |
| Team results under the pre-registered rule (truncation scored wrong, ties broken at random) were presented as raw correctness; `hidden_profile_v2-10016` had two gold votes and a truncated third response | significant | Demo and note give both: scored 0/0/8, at least two gold votes 0/1/7 |
| The note presented the single-agent availability as new; v0.2 had already reported a 300/300 single-view rule (A2) | significant | The note names both rules and arms and says the bound is elementary |
| The matched bound holds only for answers in `answer_set`; a scorer crediting an undeclared output voids it | significant | Documented in the module, README and a test |
| The audit's additive-support assumption was not stated where a user decides to use it | significant | Stated in README and `writing-an-environment.md` |
| Documents disagreed on whether a model used the v0.2 shortcut ("partly did") | significant | Reworded to what the data shows; a dated note added to A2 |
| `check_matched_inputs` coerced a string answer set, non-string ids, non-text inputs and non-boolean scorer results | minor | Reported as construction or oracle errors |
| The variant-id check refused ids appearing in identical text (no information) and was quadratic | minor | Removed |
| `answer_disclosure` docs overstated its scope | minor | Exact matched form and known misses listed |
| `inputs_digest` docstring implied it covers gold answers | minor | Reworded |
| Learned-probe interval narrower than the fit variance; the probe was removed from the diagnostic, not repaired | minor | Stated in `decisions.md` and the note |
| Two historical "17 of 40" claims lost machine verification | minor | Re-registered against `results_v0.2.json`, a byte copy of the v0.2 file |
| Gate did not validate `trainable_agents`, `seed`; config values coerced through `float()`; `train` printed a traceback on a bad config | minor | Validated; clean error |
| `validate_grid` accepted string booleans, float seeds, duplicate models | minor | Rejected |
| `CITATION.cff` version unchecked; CI hardcoded the version | minor | Test added; CI reads the version from metadata |
| Docs site nav published development logs; index stale (thirteen checks) | minor | Nav reorganised into guide and research record; index rewritten |
| Partial-input baselines and contrast sets not cited | minor | Cited after fetching (one id supplied by the reviewer was wrong; that work is marked UNVERIFIED) |

## Not changed, with reasons

- **`answer_disclosure` misses `The correct answer is: X` and dash forms.**
  Widening the pattern is new detection; the misses are documented instead.
- **Repeated split-half fitting for the learned probe.** New statistical work;
  the interval's narrowness is stated instead.
- **A `degenerate` status when every variant has one answer under
  `require_balanced=False`.** The bound reported (1.0) is already correct.
- **`CLAUDE.md` references in docstrings.** They point at the repository's
  published integrity rules and are kept.
- **Summary-only card output, moving `matplotlib` to an extra, importing the
  example environment from the package, removing deprecated `Env`/`Task`.**
  Reasonable, but feature or API work outside a release fix.
- **Bracketed note on the v0 "the same as a single agent" sentence.** The text
  was moved verbatim as a historical record.
- **`.env` loaded relative to the installed package (`grapevine/settings.py`).**
  Pre-existing; affects only paid runs, none of which this release makes.
