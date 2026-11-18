# Release checklist: v0.1.0, then v0.2.0 — for Samarth's approval

**The rule for every step below.** No merge, no tag, no GitHub release, no PyPI
upload and no announcement happens unless (a) every GitHub CI job has passed
on the exact commit concerned, and (b) Samarth has approved that specific
step. A red, pending, cancelled or partial run means stop. CI passing elsewhere,
or locally, does not count.

Done so far: the v0.1.0 PR is opened (step 1), with Samarth's approval to
prepare and open it. Nothing has been merged, tagged, published or announced.

## 0. Decisions to approve before anything is pushed

- [ ] The Validity Card reclassification (`docs/validity-card.md`): `fail` only
      on a confirmed shortcut; `measured` for a partial-information advantage;
      `inconclusive` below 20 tasks. Approve, or say what to change.
- [ ] The label correction: the 40 v0 surfacing labels are model labels
      (`docs/audit_surfacing_labels.md`). Approve the wording.
- [ ] `venue_choice` as the default and supported environment, with v0 and
      `hidden_profile_v2` kept as documented flawed case studies.
- [x] README links: now absolute, on `main`; a test requires every one to point
      at a file in the repository. They resolve once `v0.2` is merged.

## 1. v0.1.0: the audited case study

1. ~~Open the PR in `pr-v0.1.0.md`~~ — opened 2026-11-17 as
   https://github.com/Samarth-Hiremath1/Grapevine/pull/1, head `cdf828d`, which
   adds the surfacing-label correction to the 16 reviewed commits.
   **CI status: green on `cdf828d`.** Its only job, `lint-and-test` (run
   44205827782), was blocked for attempts 1–3 by a GitHub account billing lock
   ("your account is locked due to a billing issue"); no step ran. Attempt 4,
   on 2026-11-18 after the lock was lifted, passed every step, including the
   unpinned training-extra install and the CPU GRPO smoke test:
   https://github.com/Samarth-Hiremath1/Grapevine/actions/runs/44205827782/job/134662980159
2. ~~**CI gate.**~~ Met on `cdf828d` (item 1). **CI gate.** Every check on the PR must pass on its head commit. If any fails,
   stop and fix on `audit/pre-publication`; do not merge red. The branch's
   workflow is the older one (one `lint-and-test` job, unpinned `trl>=0.11`).
3. ~~Merge~~ — merged 2026-11-18 with Samarth's approval, as merge commit
   `681d6dc` on `main` (parents `40dc112`, `cdf828d`). **CI on `681d6dc`:
   green**, every step:
   https://github.com/Samarth-Hiremath1/Grapevine/actions/runs/44265683723/job/134669497835
   ~~Tag~~ — `v0.1.0` tagged 2026-11-18 with Samarth's approval: an annotated
   tag (`976b341`, "v0.1.0: the audited case study") on `681d6dc`, pushed to
   GitHub. It triggered no workflow: `main` carries only `ci.yml`, which runs
   on pushes to `main` and on PRs. No GitHub release was created and nothing
   was uploaded to PyPI.

## 2. v0.2: push the branch and open the PR

Depends on 1: `v0.2` is cut from `audit/pre-publication`, so once that is in
`main` the PR shows only the v0.2 work.

Done 2026-11-18 with Samarth's approval: `v0.2` pushed and opened as
https://github.com/Samarth-Hiremath1/Grapevine/pull/2, titled "v0.2: the audit
as a tool, venue_choice, and smoke-tested GRPO wiring", with the body in
`pr-v0.2.md`.

4. **CI gate.** Every one of the five jobs must pass on the PR's head commit.
   First run on GitHub, on `843c04c` (run 44267547203), all green:
   https://github.com/Samarth-Hiremath1/Grapevine/actions/runs/44267547203
   - [x] `core` — lint, types, every reproducibility check (including the ~3 min
         calibration study), `verify-claims`, the test suite
   - [x] `tests` on Python 3.11, 3.12 and 3.13
   - [x] `docs` — `mkdocs build --strict`
   - [x] `package` — build, `twine check --strict`, examples against the bare wheel
   - [x] `rl-smoke` — the GRPO smoke and isolation tests with the `[rl]` extra

   Any later push to `v0.2` (this record included) re-runs all five, and the
   gate applies to the head commit at merge time. Do not merge, tag or publish
   on a red or partial run.
5. Read `docs/review-v0.2.md` and `docs/review-v0.2-response.md` before merging.
6. ~~Merge~~ — merged 2026-11-18 with Samarth's approval, as merge commit
   `6cba4e5` on `main` (parents `681d6dc`, `5fbf3d6`). **CI on `6cba4e5`:
   green**, all five jobs (run 44271617545):
   https://github.com/Samarth-Hiremath1/Grapevine/actions/runs/44271617545
   The merge started only `CI`; `release.yml` runs on `v*` tags alone.

## 3. Before the first PyPI upload

Depends on 2 merged with CI green.

6. **README links.** Already absolute (`blob/main/...`, `raw.githubusercontent.com`
   for the figure), and tested to point at real files. After the merge, open
   two or three on GitHub to confirm they resolve.
7. **Trusted publishing.** On PyPI, add a pending trusted publisher for
   `grapevine-mas`: this repository, workflow `release.yml`, environment `pypi`.
   On GitHub, create the environment `pypi` with yourself as a required
   reviewer, so a tag alone cannot publish.
8. **Private vulnerability reporting.** Enable it in the repository's Security
   settings (`SECURITY.md` points to it).
9. **Docs hosting.** Nothing deploys the site. Choose GitHub Pages or Read the
   Docs, and update the `Documentation` URL in `pyproject.toml`.
10. **Changelog date.** Change `CHANGELOG.md`'s "0.2.0 — unreleased" to the
    release date, through a PR with green CI.

## 4. Tag v0.2.0 and publish

Depends on 3, with CI green on the commit to be tagged.

```bash
git checkout main && git pull
git tag -a v0.2.0 -m "v0.2.0"
git push origin v0.2.0
```

11. **CI gate, again.** `release.yml` re-runs the full test suite and the build
    checks on the tag before publishing, and waits for your approval in the
    `pypi` environment. Approve only after its `build` job is green.
12. Create the GitHub release from `CHANGELOG.md`'s 0.2.0 section.

## 5. Announce

13. `announcement.md` is a draft. Nothing is posted until you post it.

## Known limitations shipping with 0.2.0

Stated in the docs; none blocks the release, but each should be known:

- `solo_solvability` and `reward_hacking` report `measured`, not `pass`, for any
  environment whose answer is decided by summed evidence; whether a measured
  advantage is acceptable is the user's judgement.
- Probes and the twin test see support and name counts per block, not wording,
  order or length.
- The condition prompts' layout is not audited; `hidden_profile_v2`'s
  full-information prompt carries a cue.
- Every fixture was written by the author of the checks.
- `hidden_profile_v2` and v0 `hidden_profile` fail their audits and are shipped
  as documented case studies; the GRPO configs use `venue_choice`, which passes.
  There are no training results.
