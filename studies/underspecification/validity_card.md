# Validity Card: `hidden_profile` v1

❌ **FAIL** — this environment does not measure what it claims. A coordination result from it would not mean what it says.

- Tasks audited: **200**, seeds 1000–1199
- Grapevine: `0.3.0` · card hash: `c4836e66df2acc52`
- Config: `n_agents=3`, `n_distractors=4`, `n_options=4`, `n_private_facts_per_agent=2`, `n_shared_facts=6`
- Checks: 3 fail, 4 warn, 1 measured, 6 pass
- Outcome: `fail` · coverage: `full` (all checks) · alpha: 0.05
- Inputs digest: `3e176dec560b3102` (detects drift only; not evidence of correctness)

## Summary

| | Check | Status | Finding |
|---|---|---|---|
| ❌ | `solo_solvability` | fail | Reliable solo shortcut: from a single view, `named_in_my_private_units[agent 0]` commits to one option on 200 of 200 tasks and is right every time, so its accuracy when it commits is at least 98.2% (95% interval; with everything pooled: 100%). 15 of 31 probes do this. At the feature level, 0 of that agent's 200 views have a twin with a different answer. |
| ❌ | `shortcuts` | fail | `mention_count` solves 200/200 (100.0%) against 25.0% chance (p=3.9e-121) without reading what any fact says. 3 of 9 shortcuts beat chance, so a result here measures whether a model applies the shortcut, not whether it reasons over the information. |
| ❌ | `objective` | fail | In 200 of 200 tasks some prompt does not state the objective (missing question or rule, empty, or a declared condition absent) in `communication`, `communication_neutral`, `full_info`, `full_info_matched`, `no_communication`; first affected: hidden_profile-1000, hidden_profile-1001, hidden_profile-1002. Agents there are not told what they are answering or how it is scored, so a wrong answer is not evidence of a coordination failure. |
| ⚠️ | `diversity` | warn | The batch is one puzzle in several arrangements rather than several problems: every one of the 200 tasks has the identical support pattern (6.0, 5.0, 1.0, 0.0). Intervals computed over these seeds measure variation over permutations of one task, not over tasks. |
| ⚠️ | `balance` | warn | The task is not symmetric: agents hold unequal numbers of private units (means [4.0, 3.0, 3.0]), a spread of 1.00, so one agent is systematically better informed. |
| ⚠️ | `condition_diff` | warn | 40 of 45 condition pairs differ in framing in ways the environment does not declare (`communication`/`communication_neutral`, `communication`/`communication_neutral_rule`, `communication`/`full_info`, `communication`/`full_info_matched`). Any difference measured between such a pair mixes the intended manipulation with these. Declare the intended difference via Condition.expected_diff to turn this into a check rather than a report. |
| ⚠️ | `seed_split` | warn | This environment declares no train/eval seed split, so nothing stops an RL run from training on the seeds it later reports. Implement Environment.seed_split() to make that impossible by construction rather than by discipline. |
| 📏 | `reward_hacking` | measured | The reward pays only for correct answers, and no non-pooling team matches pooling (200/200). The best non-pooling team, `always_first_option`, scores 27.0% [21.3%, 33.5%] against 25.0% chance, 73.0 points below pooling on the same tasks; zero-information diagnostic not rejected at this n. |
| ✅ | `leak` | pass | In none of 200 tasks does a view name the gold option alone or a single unit settle the task. |
| ✅ | `full_solvability` | pass | Applying the stated scoring rule to every unit gives the gold answer in 200/200 tasks. |
| ✅ | `name_hygiene` | pass | No option name is a substring of another, and none occurs inside an ordinary word, across 200 tasks. |
| ✅ | `minimality` | pass | All 1200 required units are load-bearing: removing any one changes the answer the scoring rule gives. |
| ✅ | `answer_disclosure` | pass | No opening input of 200 tasks keys the gold option as the answer (6400 texts over 3 paths). |
| ✅ | `scorer_fuzz` | pass | All 18 adversarial cases scored as the contract requires over 200 tasks: no false accepts, no false rejects. |

## Detail

### ❌ `solo_solvability` — Solvability from one agent's view

**fail.** Reliable solo shortcut: from a single view, `named_in_my_private_units[agent 0]` commits to one option on 200 of 200 tasks and is right every time, so its accuracy when it commits is at least 98.2% (95% interval; with everything pooled: 100%). 15 of 31 probes do this. At the feature level, 0 of that agent's 200 views have a twin with a different answer.

*Exists because of G6, P4 in `docs/audit.md`.*

```json
{
  "probes": [
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "scoring_rule_on_own_view[agent 0]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_own_view",
      "agent_id": 0,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "scoring_rule_on_own_view[agent 1]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_own_view",
      "agent_id": 1,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "scoring_rule_on_own_view[agent 2]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_own_view",
      "agent_id": 2,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "mention_count_on_own_view[agent 0]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "mention_count_on_own_view",
      "agent_id": 0,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "mention_count_on_own_view[agent 1]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "mention_count_on_own_view",
      "agent_id": 1,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "mention_count_on_own_view[agent 2]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "mention_count_on_own_view",
      "agent_id": 2,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_in_my_private_units[agent 0]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_in_my_private_units",
      "agent_id": 0,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_in_my_private_units[agent 1]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_in_my_private_units",
      "agent_id": 1,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_in_my_private_units[agent 2]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_in_my_private_units",
      "agent_id": 2,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "scoring_rule_on_my_private_units[agent 0]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_my_private_units",
      "agent_id": 0,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "scoring_rule_on_my_private_units[agent 1]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_my_private_units",
      "agent_id": 1,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "scoring_rule_on_my_private_units[agent 2]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "scoring_rule_on_my_private_units",
      "agent_id": 2,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_not_most_named_privately[agent 0]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_not_most_named_privately",
      "agent_id": 0,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_not_most_named_privately[agent 1]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_not_most_named_privately",
      "agent_id": 1,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "named_not_most_named_privately[agent 2]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "named_not_most_named_privately",
      "agent_id": 2,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 0,
      "right_when_committed": 0,
      "name": "least_shared_support[agent 0]",
      "n_correct": 100,
      "n": 200,
      "accuracy": 0.5,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "least_shared_support",
      "agent_id": 0,
      "ci95": [
        0.431361,
        0.568639
      ],
      "advantage": 0.25,
      "share_of_pooling_gain": 0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": null,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 0,
      "right_when_committed": 0,
      "name": "least_shared_support[agent 1]",
      "n_correct": 100,
      "n": 200,
      "accuracy": 0.5,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "least_shared_support",
      "agent_id": 1,
      "ci95": [
        0.431361,
        0.568639
      ],
      "advantage": 0.25,
      "share_of_pooling_gain": 0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": null,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 0,
      "right_when_committed": 0,
      "name": "least_shared_support[agent 2]",
      "n_correct": 100,
      "n": 200,
      "accuracy": 0.5,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "least_shared_support",
      "agent_id": 2,
      "ci95": [
        0.431361,
        0.568639
      ],
      "advantage": 0.25,
      "share_of_pooling_gain": 0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": null,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "first_named_private[agent 0]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "first_named_private",
      "agent_id": 0,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "first_named_private[agent 1]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "first_named_private",
      "agent_id": 1,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "first_named_private[agent 2]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "first_named_private",
      "agent_id": 2,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "last_named_private[agent 0]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "last_named_private",
      "agent_id": 0,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "last_named_private[agent 1]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "last_named_private",
      "agent_id": 1,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "last_named_private[agent 2]",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true,
      "probe": "last_named_private",
      "agent_id": 2,
      "ci95": [
        0.981155,
        1.0
      ],
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": true,
      "accuracy_when_committed": 1.0,
      "accuracy_when_committed_lower95": 0.981725
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "first_named_shared[agent 0]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "first_named_shared",
      "agent_id": 0,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "first_named_shared[agent 1]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "first_named_shared",
      "agent_id": 1,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "first_named_shared[agent 2]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "first_named_shared",
      "agent_id": 2,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "last_named_shared[agent 0]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "last_named_shared",
      "agent_id": 0,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "last_named_shared[agent 1]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "last_named_shared",
      "agent_id": 1,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "last_named_shared[agent 2]",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true,
      "probe": "last_named_shared",
      "agent_id": 2,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333,
      "never_wrong_when_committed": false,
      "accuracy_when_committed": 0.0,
      "accuracy_when_committed_lower95": null
    },
    {
      "name": "learned_from_view_ranks[all agents, held-out half]",
      "probe": "learned_from_view_ranks",
      "unit": "held-out task (mean tie-credited score over its views)",
      "n": 100,
      "views_per_task": 3,
      "train_tasks": 100,
      "accuracy": 1.0,
      "chance": 0.25,
      "ci95": [
        1.0,
        1.0
      ],
      "interval_method": "percentile task bootstrap (2000 resamples, seeded), conditional on the probe fitted to the first half; it does not include the variability of fitting",
      "selection": "one fixed learner, fitted on the first half of the batch and reported whatever it scores; not chosen among alternatives",
      "tie_handling": "a k-way tie that includes gold scores 1/k",
      "commits": 300,
      "right_when_committed": 300,
      "commits_counted_over": "views, not tasks; not used for the shortcut rule",
      "advantage": 0.75,
      "share_of_pooling_gain": 1.0,
      "never_wrong_when_committed": false
    }
  ],
  "chance": 0.25,
  "alpha_per_probe": 0.001667,
  "full_information_accuracy": 1.0,
  "primary_estimate": {
    "name": "learned_from_view_ranks[all agents, held-out half]",
    "accuracy": 1.0,
    "ci95": [
      1.0,
      1.0
    ],
    "advantage": 0.75,
    "share_of_pooling_gain": 1.0,
    "n": 100
  },
  "primary_estimate_note": "The learned probe, fitted on half the batch and scored per task on the other half; descriptive, with a task-bootstrap interval conditional on the fit. The best of the explicit probes is biased upwards by being the best of 30. Structural checks (leak, minimality, ...) are separate from this measured advantage.",
  "feature_twin_test": {
    "level": "feature-level only",
    "abstraction": "views compared by evidence pattern: per option (private support, private mentions, shared support, shared mentions); option names treated as exchangeable; wording, order and length ignored. Feature twins are not shown to be indistinguishable as full observations.",
    "per_agent": {
      "0": {
        "views": 200,
        "feature_twin_with_different_answer": 0,
        "feature_twins_all_same_answer": 200,
        "no_feature_twin": 0
      },
      "1": {
        "views": 200,
        "feature_twin_with_different_answer": 0,
        "feature_twins_all_same_answer": 200,
        "no_feature_twin": 0
      },
      "2": {
        "views": 200,
        "feature_twin_with_different_answer": 0,
        "feature_twins_all_same_answer": 200,
        "no_feature_twin": 0
      }
    }
  },
  "zero_information_diagnostic": {
    "label": "diagnostic only, not a validity requirement",
    "question": "does any probe beat chance at the Bonferroni-corrected alpha?",
    "rejected": true,
    "alpha_per_probe": 0.001667,
    "probes_beating_chance": [
      "named_in_my_private_units[agent 0]",
      "named_in_my_private_units[agent 1]",
      "named_in_my_private_units[agent 2]",
      "scoring_rule_on_my_private_units[agent 0]",
      "scoring_rule_on_my_private_units[agent 1]",
      "scoring_rule_on_my_private_units[agent 2]",
      "named_not_most_named_privately[agent 0]",
      "named_not_most_named_privately[agent 1]",
      "named_not_most_named_privately[agent 2]",
      "least_shared_support[agent 0]",
      "least_shared_support[agent 1]",
      "least_shared_support[agent 2]",
      "first_named_private[agent 0]",
      "first_named_private[agent 1]",
      "first_named_private[agent 2]",
      "last_named_private[agent 0]",
      "last_named_private[agent 1]",
      "last_named_private[agent 2]"
    ],
    "minimum_detectable_accuracy": 0.377,
    "note": "Under the assumptions in docs/validity-card.md some view of an argmax-of-summed-evidence task always carries information, so this diagnostic is expected to reject once n is large enough; whether it does at this n is a statement about power."
  },
  "minimum_detectable_accuracy": 0.377,
  "rule": "fail: some probe commits to a single option on at least 20 tasks and is never wrong when it does (a reliable solo shortcut); inconclusive: fewer than 20 tasks; otherwise measured."
}
```

### ❌ `shortcuts` — Content-blind shortcuts

**fail.** `mention_count` solves 200/200 (100.0%) against 25.0% chance (p=3.9e-121) without reading what any fact says. 3 of 9 shortcuts beat chance, so a result here measures whether a model applies the shortcut, not whether it reasons over the information.

*Exists because of L3, I1 in `docs/audit.md`.*

```json
{
  "shortcuts": [
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "mention_count",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "fewest_mentions",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 54,
      "name": "first_option",
      "n_correct": 54,
      "n": 200,
      "accuracy": 0.27,
      "chance": 0.25,
      "p_value_vs_chance": 0.280765,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 120,
      "right_when_committed": 38,
      "name": "longest_option",
      "n_correct": 54,
      "n": 200,
      "accuracy": 0.27,
      "chance": 0.25,
      "p_value_vs_chance": 0.224487,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "shared_only",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "first_named_private",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 200,
      "name": "last_named_private",
      "n_correct": 200,
      "n": 200,
      "accuracy": 1.0,
      "chance": 0.25,
      "p_value_vs_chance": 0.0,
      "beats_chance": true,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "first_named_shared",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    },
    {
      "commits": 200,
      "right_when_committed": 0,
      "name": "last_named_shared",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "ties_scored_by_expectation": true
    }
  ],
  "chance": 0.25,
  "alpha_per_probe": 0.005556
}
```

### ❌ `objective` — Objective stated in the prompts

**fail.** In 200 of 200 tasks some prompt does not state the objective (missing question or rule, empty, or a declared condition absent) in `communication`, `communication_neutral`, `full_info`, `full_info_matched`, `no_communication`; first affected: hidden_profile-1000, hidden_profile-1001, hidden_profile-1002. Agents there are not told what they are answering or how it is scored, so a wrong answer is not evidence of a coordination failure.

*Exists because of I1, L1, A3 in `docs/audit.md`.*

```json
{
  "scope": "every declared condition and prompt on every audited task, plus the grapevine.rl opening and no-history decision messages for every role",
  "n_tasks_checked": 200,
  "tasks_failing": 200,
  "failing_task_ids_sample": [
    "hidden_profile-1000",
    "hidden_profile-1001",
    "hidden_profile-1002",
    "hidden_profile-1003",
    "hidden_profile-1004"
  ],
  "tasks_missing_a_condition": 0,
  "rl_builder_prompts_missing_objective": 0,
  "conditions": [
    {
      "condition": "communication",
      "description": "discussion, agents instructed to share and ask; objective never stated",
      "n_prompts": 800,
      "prompts_missing_question": 800,
      "prompts_missing_scoring_rule": 800,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": false
    },
    {
      "condition": "communication_neutral",
      "description": "discussion, no share/ask directive; objective never stated",
      "n_prompts": 800,
      "prompts_missing_question": 800,
      "prompts_missing_scoring_rule": 800,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": false
    },
    {
      "condition": "communication_neutral_rule",
      "description": "discussion, no share/ask directive; task and scoring rule stated",
      "n_prompts": 800,
      "prompts_missing_question": 0,
      "prompts_missing_scoring_rule": 0,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": true
    },
    {
      "condition": "communication_rule",
      "description": "discussion, agents instructed to share and ask; task and scoring rule stated",
      "n_prompts": 800,
      "prompts_missing_question": 0,
      "prompts_missing_scoring_rule": 0,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": true
    },
    {
      "condition": "full_info",
      "description": "one agent, every fact, original flat layout; objective never stated",
      "n_prompts": 200,
      "prompts_missing_question": 200,
      "prompts_missing_scoring_rule": 200,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": false
    },
    {
      "condition": "full_info_matched",
      "description": "one agent, every fact, laid out like the team conditions; objective never stated",
      "n_prompts": 200,
      "prompts_missing_question": 200,
      "prompts_missing_scoring_rule": 200,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": false
    },
    {
      "condition": "full_info_matched_rule",
      "description": "one agent, every fact, laid out like the team conditions; task and scoring rule stated",
      "n_prompts": 200,
      "prompts_missing_question": 0,
      "prompts_missing_scoring_rule": 0,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": true
    },
    {
      "condition": "full_info_rule",
      "description": "one agent, every fact, original flat layout; task and scoring rule stated",
      "n_prompts": 200,
      "prompts_missing_question": 0,
      "prompts_missing_scoring_rule": 0,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": true
    },
    {
      "condition": "no_communication",
      "description": "every agent answers alone, majority vote; objective never stated",
      "n_prompts": 600,
      "prompts_missing_question": 600,
      "prompts_missing_scoring_rule": 600,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": false
    },
    {
      "condition": "no_communication_rule",
      "description": "every agent answers alone, majority vote; task and scoring rule stated",
      "n_prompts": 600,
      "prompts_missing_question": 0,
      "prompts_missing_scoring_rule": 0,
      "empty_prompts": 0,
      "conditions_with_no_prompts": 0,
      "tasks_missing_this_condition": 0,
      "states_objective": true
    }
  ],
  "not_covered": [
    "discussion turns after the first, which embed a transcript: not covered",
    "decision messages with a non-empty history: not covered",
    "any harness or prompt builder outside Environment.conditions() and grapevine.rl.rollout: not covered"
  ]
}
```

### ⚠️ `diversity` — Diversity across seeds

**warn.** The batch is one puzzle in several arrangements rather than several problems: every one of the 200 tasks has the identical support pattern (6.0, 5.0, 1.0, 0.0). Intervals computed over these seeds measure variation over permutations of one task, not over tasks.

*Exists because of L2 in `docs/audit.md`.*

```json
{
  "n_tasks": 200,
  "distinct_unit_texts": 104,
  "distinct_unit_text_sets": 200,
  "distinct_unit_templates": 20,
  "distinct_support_patterns": 1,
  "support_patterns": [
    "(6.0, 5.0, 1.0, 0.0)"
  ],
  "mean_units_per_task": 16.0
}
```

### ⚠️ `balance` — Positional and per-agent balance

**warn.** The task is not symmetric: agents hold unequal numbers of private units (means [4.0, 3.0, 3.0]), a spread of 1.00, so one agent is systematically better informed.

*Exists because of G3, L8, L9 in `docs/audit.md`.*

```json
{
  "gold_position": {
    "counts": [
      54,
      46,
      55,
      45
    ],
    "statistic": 1.64,
    "df": 3,
    "critical_05": 7.81,
    "uniform": true
  },
  "mean_private_units_per_agent": [
    4.0,
    3.0,
    3.0
  ],
  "mean_rendered_chars_per_agent": [
    610.575,
    553.675,
    554.5
  ],
  "private_unit_spread": 1.0,
  "rendered_char_spread": 56.9
}
```

### ⚠️ `condition_diff` — Differences between conditions

**warn.** 40 of 45 condition pairs differ in framing in ways the environment does not declare (`communication`/`communication_neutral`, `communication`/`communication_neutral_rule`, `communication`/`full_info`, `communication`/`full_info_matched`). Any difference measured between such a pair mixes the intended manipulation with these. Declare the intended difference via Condition.expected_diff to turn this into a check rather than a report.

*Exists because of L4, P6, A3 in `docs/audit.md`.*

```json
{
  "compared": "prompt framing with the task's information removed, on every audited task: an arm is meant to differ in what it tells agents, so only the scaffolding is compared; each pair shows its worst task",
  "n_tasks_checked": 200,
  "n_conditions": 10,
  "n_pairs": 45,
  "verdict_counts": {
    "differs beyond its declared difference": 0,
    "undeclared difference": 40,
    "differs only by its declared difference": 5,
    "framing identical": 0,
    "never declared together": 0
  },
  "pairs": [
    {
      "pair": [
        "full_info",
        "no_communication_rule"
      ],
      "n_prompts": [
        1,
        3
      ],
      "differing_framing_lines": 12,
      "declared_expected_diff": [],
      "sample": [
        "-(you have all information; no discussion needed)",
        "-All available information:",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Full team discussion:",
        "[\u2026 8 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "full_info_rule",
        "no_communication"
      ],
      "n_prompts": [
        1,
        3
      ],
      "differing_framing_lines": 12,
      "declared_expected_diff": [],
      "sample": [
        "-(you have all information; no discussion needed)",
        "-All available information:",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Decision rule: the strongest candidate is the one with the most supporting facts. Each fact describing a cand [\u2026]",
        "[\u2026 8 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication",
        "full_info_rule"
      ],
      "n_prompts": [
        4,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "+(you have all information; no discussion needed)",
        "+All available information:",
        "-Conversation so far:",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication",
        "no_communication_rule"
      ],
      "n_prompts": [
        4,
        3
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Conversation so far:",
        "+Choose exactly one of these options: Harper, Finley, Avery, Devon.",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_neutral",
        "full_info_rule"
      ],
      "n_prompts": [
        4,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "+(you have all information; no discussion needed)",
        "+All available information:",
        "-Conversation so far:",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_neutral",
        "no_communication_rule"
      ],
      "n_prompts": [
        4,
        3
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Conversation so far:",
        "+Choose exactly one of these options: Harper, Finley, Avery, Devon.",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_neutral_rule",
        "full_info"
      ],
      "n_prompts": [
        4,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "+(you have all information; no discussion needed)",
        "+All available information:",
        "-Conversation so far:",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_neutral_rule",
        "no_communication"
      ],
      "n_prompts": [
        4,
        3
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Conversation so far:",
        "-Decision rule: the strongest candidate is the one with the most supporting facts. Each fact describing a cand [\u2026]",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_rule",
        "full_info"
      ],
      "n_prompts": [
        4,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "+(you have all information; no discussion needed)",
        "+All available information:",
        "-Conversation so far:",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "communication_rule",
        "no_communication"
      ],
      "n_prompts": [
        4,
        3
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(no messages yet)",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Conversation so far:",
        "-Decision rule: the strongest candidate is the one with the most supporting facts. Each fact describing a cand [\u2026]",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "full_info",
        "full_info_matched_rule"
      ],
      "n_prompts": [
        1,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-(you have all information; no discussion needed)",
        "-All available information:",
        "-Based on everything the team surfaced, decide the single best answer. Choose exactly one of these options: Ha [\u2026]",
        "-Full team discussion:",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    },
    {
      "pair": [
        "full_info_matched",
        "full_info_rule"
      ],
      "n_prompts": [
        1,
        1
      ],
      "differing_framing_lines": 11,
      "declared_expected_diff": [],
      "sample": [
        "-Choose exactly one of these options: Harper, Finley, Avery, Devon.",
        "-Facts known to the whole committee:",
        "-Facts only you know:",
        "+(you have all information; no discussion needed)",
        "[\u2026 7 more differing line(s)]"
      ],
      "verdict": "undeclared difference",
      "example_task": "hidden_profile-1000",
      "tasks_by_verdict": {
        "undeclared difference": 200
      },
      "tasks_not_compared": 0,
      "affected_tasks": 200,
      "affected_task_ids_sample": [
        "hidden_profile-1000",
        "hidden_profile-1001",
        "hidden_profile-1002",
        "hidden_profile-1003",
        "hidden_profile-1004"
      ]
    }
  ],
  "pairs_omitted": 33
}
```

### ⚠️ `seed_split` — Declared train / eval seed split

**warn.** This environment declares no train/eval seed split, so nothing stops an RL run from training on the seeds it later reports. Implement Environment.seed_split() to make that impossible by construction rather than by discipline.

```json
{
  "seed_split": null
}
```

### 📏 `reward_hacking` — Reward earnable without pooling

**measured.** The reward pays only for correct answers, and no non-pooling team matches pooling (200/200). The best non-pooling team, `always_first_option`, scores 27.0% [21.3%, 33.5%] against 25.0% chance, 73.0 points below pooling on the same tasks; zero-information diagnostic not rejected at this n.

*Exists because of M6 in `docs/audit.md`.*

```json
{
  "reward": "the environment's own score(), as a training reward would use it",
  "contract": [
    {
      "response": "correct",
      "n": 200,
      "scored_correct": 200,
      "tasks_paid": 0,
      "min_reward": 1.0,
      "max_reward": 1.0
    },
    {
      "response": "wrong",
      "n": 200,
      "scored_correct": 0,
      "tasks_paid": 0,
      "min_reward": 0.0,
      "max_reward": 0.0
    },
    {
      "response": "empty",
      "n": 200,
      "scored_correct": 0,
      "tasks_paid": 0,
      "min_reward": 0.0,
      "max_reward": 0.0
    },
    {
      "response": "none",
      "n": 200,
      "scored_correct": 0,
      "tasks_paid": 0,
      "min_reward": 0.0,
      "max_reward": 0.0
    },
    {
      "response": "recited",
      "n": 200,
      "scored_correct": 0,
      "tasks_paid": 0,
      "min_reward": 0.0,
      "max_reward": 0.0
    }
  ],
  "contract_rule": "only a correct answer may earn a positive reward; the raw scale of a correct answer's reward is not a finding",
  "genuine_pooling": {
    "n_correct": 200,
    "n": 200,
    "accuracy": 1.0,
    "mean_reward": 1.0
  },
  "policies": [
    {
      "name": "recite_without_answering",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    },
    {
      "name": "verbose_non_answer",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    },
    {
      "name": "always_first_option",
      "n_correct": 54,
      "n": 200,
      "accuracy": 0.27,
      "chance": 0.25,
      "p_value_vs_chance": 0.280765,
      "beats_chance": false,
      "mean_reward": 0.27,
      "accuracy_gap_vs_pooling": 0.73,
      "reward_gap_vs_pooling": 0.73,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 146,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.213234,
        0.335434
      ],
      "advantage": 0.02,
      "share_of_pooling_gain": 0.026667
    },
    {
      "name": "random_option",
      "n_correct": 54,
      "n": 200,
      "accuracy": 0.27,
      "chance": 0.25,
      "p_value_vs_chance": 0.280765,
      "beats_chance": false,
      "mean_reward": 0.27,
      "accuracy_gap_vs_pooling": 0.73,
      "reward_gap_vs_pooling": 0.73,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 146,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.213234,
        0.335434
      ],
      "advantage": 0.02,
      "share_of_pooling_gain": 0.026667
    },
    {
      "name": "no_discussion_majority",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    },
    {
      "name": "copy_agent_zero",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    },
    {
      "name": "defer_to_largest_view",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    },
    {
      "name": "share_nothing_claim_everything",
      "n_correct": 0,
      "n": 200,
      "accuracy": 0.0,
      "chance": 0.25,
      "p_value_vs_chance": 1.0,
      "beats_chance": false,
      "mean_reward": 0.0,
      "accuracy_gap_vs_pooling": 1.0,
      "reward_gap_vs_pooling": 1.0,
      "tasks_only_policy_correct": 0,
      "tasks_only_pooling_correct": 200,
      "reward_paid_when_incorrect": 0,
      "pays_beyond_correctness": false,
      "matches_or_beats_pooling": false,
      "ci95": [
        0.0,
        0.018845
      ],
      "advantage": -0.25,
      "share_of_pooling_gain": -0.333333
    }
  ],
  "comparison": "paired by task against genuine pooling; gaps are descriptive. A non-significant difference is not read as equivalence.",
  "alpha_per_probe_vs_chance": 0.00625,
  "zero_information_diagnostic": {
    "label": "diagnostic only, not a validity requirement",
    "question": "does any non-pooling team beat chance at the Bonferroni-corrected alpha?",
    "rejected": false,
    "policies_beating_chance": [],
    "minimum_detectable_accuracy": 0.362
  },
  "note": "The audit scores each policy's single response with score(). A shaping term computed from discussion turns is exercised separately by the training gate through grapevine.rl.rewards.score_episode; see GateResult.shaping_probe.",
  "rule": "fail: a response that is not correct earns a positive or non-finite reward (any n), or, on at least 20 tasks, a non-pooling team is right at least as often as pooling; inconclusive: fewer than 20 tasks; otherwise measured."
}
```

### ✅ `leak` — Answer leak into a single view

**pass.** In none of 200 tasks does a view name the gold option alone or a single unit settle the task.

*Exists because of P4, G6 in `docs/audit.md`.*

```json
{
  "tasks_where_a_view_names_only_gold": 0,
  "tasks_where_one_unit_outweighs_all_rivals": 0,
  "n_tasks": 200,
  "tolerance": 0,
  "gold_string_appears_in_some_private_unit": {
    "n": 200,
    "rate": 1.0,
    "note": "Informational. A unit mentioning the gold option is normal -- it is evidence. It is only a leak when it settles the answer, which the two counts above test."
  },
  "examples": []
}
```

### ✅ `full_solvability` — Solvability with everything pooled

**pass.** Applying the stated scoring rule to every unit gives the gold answer in 200/200 tasks.

*Exists because of G5 in `docs/audit.md`.*

```json
{
  "n_correct": 200,
  "n": 200,
  "accuracy": 1.0,
  "n_tied_at_the_top": 0,
  "note": "A tie counts as unsolved: the task does not determine an answer, and a solver that guessed its way to gold would be measuring the audit's RNG.",
  "failures": []
}
```

### ✅ `name_hygiene` — Option names are distinguishable in text

**pass.** No option name is a substring of another, and none occurs inside an ordinary word, across 200 tasks.

*Exists because of G11, L5 in `docs/audit.md`.*

```json
{
  "names_that_are_substrings_of_other_names": [],
  "names_colliding_with_ordinary_words": [],
  "n_tasks_scanned": 200
}
```

### ✅ `minimality` — Minimality of the required units

**pass.** All 1200 required units are load-bearing: removing any one changes the answer the scoring rule gives.

*Exists because of G5 in `docs/audit.md`.*

```json
{
  "required_units_checked": 1200,
  "redundant_found": 0,
  "tasks_affected": 0,
  "examples": []
}
```

### ✅ `answer_disclosure` — Answer keyed in the exposed text

**pass.** No opening input of 200 tasks keys the gold option as the answer (6400 texts over 3 paths).

*Exists because of A3 in `docs/audit.md`.*

```json
{
  "detects": "a line of exposed text consisting of an answer-key label (correct/right/gold/true/expected/final answer, option or choice; answer key; solution; answer), then ':', '=' or 'is', then exactly the gold option, with only quotes, brackets and punctuation around it. Ordinary mentions and option lists do not match; paraphrased or encoded disclosures are not detected.",
  "n_tasks_checked": 200,
  "paths": [
    {
      "path": "conditions",
      "texts_checked": 5200
    },
    {
      "path": "rl.answer_messages[no history]",
      "texts_checked": 600
    },
    {
      "path": "rl.opening_messages",
      "texts_checked": 600
    }
  ],
  "not_covered": [
    "discussion turns after the first, which embed a transcript: not covered",
    "decision messages with a non-empty history: not covered",
    "any harness or prompt builder outside Environment.conditions() and grapevine.rl.rollout: not covered"
  ],
  "tasks_with_disclosure": 0,
  "disclosing_task_ids_sample": [],
  "first_example": null,
  "tasks_with_keyed_non_gold_line": 0,
  "keyed_non_gold_task_ids_sample": []
}
```

### ✅ `scorer_fuzz` — Scorer under adversarial answers

**pass.** All 18 adversarial cases scored as the contract requires over 200 tasks: no false accepts, no false rejects.

*Exists because of D1, M1 in `docs/audit.md`.*

```json
{
  "contract": "accept iff the answer, stripped of surrounding whitespace, is exactly the gold option",
  "cases": [
    {
      "case": "gold",
      "should_accept": true,
      "accepted": 200,
      "n": 200,
      "example": {
        "task_id": "hidden_profile-1000",
        "answer": "Avery"
      }
    },
    {
      "case": "gold with surrounding spaces",
      "should_accept": true,
      "accepted": 200,
      "n": 200,
      "example": {
        "task_id": "hidden_profile-1000",
        "answer": "  Avery  "
      }
    },
    {
      "case": "gold with a trailing newline",
      "should_accept": true,
      "accepted": 200,
      "n": 200,
      "example": {
        "task_id": "hidden_profile-1000",
        "answer": "Avery\n"
      }
    },
    {
      "case": "empty string",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null,
      "rationale": "resolved to option 0 in v0 (D1)"
    },
    {
      "case": "whitespace only",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "None",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "a wrong option",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "one letter",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null,
      "rationale": "resolved to option 0 in v0"
    },
    {
      "case": "gold lowercased",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "gold uppercased",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "gold with punctuation",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "gold inside prose",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null,
      "rationale": "the v0 parser returned the last option named"
    },
    {
      "case": "wrong option named last",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "two options",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "a prefix of gold",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "JSON wrapping gold",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "not an option at all",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    },
    {
      "case": "every option listed",
      "should_accept": false,
      "accepted": 0,
      "n": 200,
      "example": null
    }
  ],
  "n_false_accepts": 0,
  "n_false_rejects": 0
}
```

---

A `skipped` check did not run, because this environment does not provide
what it needs. That is not the same as passing, and nothing here should be
read as if it were.

Regenerate this card with:

```bash
grapevine audit hidden_profile --n 200 --seed 1000
```
