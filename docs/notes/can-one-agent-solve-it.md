# Can one agent solve my multi-agent benchmark?

*Grapevine technical note, December 2026. Every number below is regenerated
by the commands under [Reproduction](#reproduction).*

## A saved example

In this repository's pre-registered v0.2 eval, task `hidden_profile_v2-10000`
asks three agents to choose a venue. The answer is Ellershaw. In the arm where
the objective is stated and the agents cannot talk, agent 0's private notes
read, in full:

```text
- Waste handling is available within the same district as Ellershaw.
- A reminder about the walk-round mentioned Pennisford.
- A minibus was hired for the site visit to Pennisford.
```

Three models saw this prompt and its two siblings. All nine solo votes were
Pennisford. Across the arm, the models' solo votes were right 2/300, 3/300 and
37/300 times (`gpt-5.6-luna`, `gpt-6-luna`, `gpt-4o-mini`). Teams of three
solo voters were scored right on 0/100, 0/100 and 8/100 tasks under the
pre-registered rule, which counts a team with a truncated response as wrong and
breaks a three-way tie at random. Counting raw votes instead, 0, 1 and 7 teams
had at least two gold votes; the `gpt-6-luna` team on `hidden_profile_v2-10016`
voted gold twice, but its third response was truncated.

Now a rule that reads only one agent's prompt: *name the option my notes
mention, but not the most.* Here that is Ellershaw, and it is Ellershaw for
agents 1 and 2 as well. Over all 300 distinct role views (each prompt was sent
byte-identically to the three models and is counted once), the rule is right
300 times, wrong 0 times, and never abstains.

So the answer was available to a single agent on every task, and the audit
battery of the time had no probe for it. On such tasks a high team score by
itself could not have established that the agents pooled their information. The models scored near zero, so
this does not show that any model used the rule, and why they voted the way
they did is open: nothing here tests a mechanism. The rule was found after
looking at these prompts, so the 300/300 is an exploratory replay of saved
text, a statement about availability rather than a test. It is a second
single-view rule on these tasks: the audit's earlier finding (A2 in
`docs/audit.md`) was that applying the scoring rule to one's own notes also
picks gold for 300/300 agents, and there, in the objective-unstated arm,
`gpt-4o-mini` voted gold 125 times in 300. This note uses the stated arm,
where the objective reached the models and they still scored near zero.

## The control: change hidden text, not visible text

To ask whether an agent *could* succeed without the information it was meant
to need, build tasks in which its input is identical while the answer changes. If every answer is right in exactly one of *k* such variants, and a
variant is chosen uniformly at random, then any policy that sees only that
input has expected accuracy at most 1/*k*: its probabilities over the
answers sum to at most one, and each variant credits a different answer.

This is the idea behind the balanced pairs of Goyal et al. (2017), who paired
each visual question with a second, similar image giving a different answer,
so that a model reading only the question could not exceed chance on the pair.
Here the agent's prompt plays the part of the question, and the other agents'
notes play the part of the image. The bound is elementary and not a new result,
and asking what part of the input suffices is the partial-input baseline of
Gururangan et al. (2018) and Poliak et al. (2018); what is new here is only the
application to one agent of a multi-agent task.

`venue_choice`, the environment Grapevine ships for coordination work, can be
matched this way. For task `venue_choice-10000`, agent 0 sees options
Marchetti, Pemberton, Halloran and Yardley; pooled, the notes favour Yardley.
To make Marchetti win, two sentences held by agent 1 exchange their templates:

```diff
- Yardley can host the poster session in one open hall according to last year's organisers.
+ Yardley is in the contact list for venue managers according to last year's organisers.
- Marchetti is in the contact list for venue managers according to last year's organisers.
+ Marchetti can host the poster session in one open hall according to last year's organisers.
```

Agent 0's prompt does not change by a byte. With one such edit per
alternative, the four variants give `check_matched_inputs` a matched, balanced
group with bound 0.25.

The construction succeeds for 492, 493 and 495 of 500 eval tasks when the
fixed agent is agent 0, 1 or 2. The 20 exclusions share one reason: for that
alternative, no other agent held a neutral note that could be swapped. Each is
listed in `studies/matched_inputs/results.json`; none is dropped silently.

A negative control checks the checker. Swapping two hidden *neutral* notes
changes another agent's input in all 1,480 groups and the answer in none. A
check that asked only whether another role holds different text would accept
all of them. `check_matched_inputs` reports all 1,480 as `unbalanced`.

## What the audit measures, and what it does not

Matched groups bound one agent on a constructed distribution; the audit
measures the original one. On `venue_choice` at 200 tasks (seeds 0–199, the CLI
default) it reports a held-out learned probe at 32.4% [29.4%, 35.5%]
single-view accuracy against 25.0% chance. The interval is a task bootstrap
conditional on the fitted probe, so it is narrower than an honest confidence
interval would be.

For the generator's modelled share distribution, the exact Bayes-optimal
single-view accuracy is 29.8%. That figure belongs to that model of the
generator and to nothing else. That the probe's interval contains it shows
neither that the probe reaches the bound nor that the two agree.

## An external example: SILO-BENCH I-04

SILO-BENCH (Zhang et al., 2026) distributes data across agents. Its task I-04
("Any Match") asks whether any agent's shard contains `ERROR`: a Boolean OR.
Read from a local checkout of the upstream repository at commit
`e74127782ed1c42fff474249961f022c063d76f2`, the six I-04 case files (2 to 100
agents) give 187 agent roles. For every role, the stored user prompt
re-renders byte for byte from the case template. For 183 roles, editing one
other agent's shard flips the answer while that role's prompt stays
byte-identical, which is a matched pair. The other 4 roles hold `ERROR`
themselves and are locally decisive: their own shard fixes the answer.

This is what an OR does: an illustration of the check, not a score on the
paper's results or a claim that the benchmark is flawed.
The system prompt was not rendered: upstream builds it at run time from the
protocol, agent id and team size, all held fixed. Tools and later messages are
not covered. No upstream data is copied into this repository; the files are
refused unless their SHA-256 digests match:

| File | SHA-256 |
|---|---|
| `benchmarks/I-04_n2.json` | `d0dbefeb0df4d0f8616ca63b2b7bf5a700ea860098d2aadf702cbd1a31a2e10c` |
| `benchmarks/I-04_n5.json` | `ee08c63230932b0c5ae7bc027ae60dafff72514027a543ea01f46b3353bb87ad` |
| `benchmarks/I-04_n10.json` | `ee0533e8fa45668c52187bef7b306f4f00850a59dce13efb373143a7540b538a` |
| `benchmarks/I-04_n20.json` | `5b3e5b504a2f48ed7221018a6e8b198a0ce6a516774c0bc927aa95abee1c3472` |
| `benchmarks/I-04_n50.json` | `f077bdff75cc92b38f05cab7a31318987394b34995dda46869a687cdb11b1b4b` |
| `benchmarks/I-04_n100.json` | `7774f0dc460beeef9dd1b389c6f5889567cf254c25adf8921a841fbe8449e4fc` |

## A second external example: SILO-BENCH I-03

I-04 is an OR, so what one shard settles is obvious in advance. Task I-03
("Distributed Vote") is an aggregation: each agent holds 25 votes for four
candidates and must name the candidate with the most votes overall. Read as
instructions, it needs every shard. The question a benchmark author would want
answered is whether the shipped *data* needs them too.

It does not. The rule *submit the most common candidate in my own shard* is right for
187 of 187 agents in the six shipped files (2 to 100 agents). Upstream's own
`compute_success_rate` gives a team that does this, and sends no messages, a
success rate of 1.0 on 6 of 6 files. The reason is in the generator
(`benchmark_generator/paradigm_i.py`, lines 172–175), which sets every second
vote to the winner before splitting the votes into consecutive shards, so each
shard gets its own majority or near it. All six files show that pattern.

So on these files a perfect I-03 score by itself cannot show that agents
combined their votes. It is a fact about six input files. No model was run; it does
not show that any model answered this way, it says nothing about the other 29
tasks or the paper's conclusions, and the agents in a file share one vote, so
187 is a count of roles, not of independent observations.

Matched variants show what the same instructions look like when the shortcut
cannot help. Hold one agent's system prompts (all three protocols, built by
upstream's own function) and user prompt fixed, and in every other shard
exchange the names of the original winner and one other candidate. Shard sizes,
candidates and the task text do not change, and each of the four candidates
wins once. This works for 186 agents and fails for 1: agent 0 in the two-agent
file, whose own lead the single other shard cannot overturn. One edit rule was
fixed in advance and no second one was tried. For the 186, any policy that
sees only its own prompts has expected accuracy at most 1/4 on a uniformly
chosen variant.

These variants are legitimate under the task's instructions but not draws from
its generator, which would practically never give an agent a shard that
disagrees with the answer. An author who wants I-03 to need communication could
spread the winner's votes unevenly over the shards; the same script would then
report how often the local rule still works. The integration is
`studies/matched_inputs/silo_vote.py`; it reads the benchmark's JSON, calls its
scorer, and hands four strings per agent to `check_matched_inputs`. Later
messages and tool results are not covered. The pinned digests are in
`studies/matched_inputs/silo_vote_results.json`.

## Limitations

- Matched groups are constructed controls, not natural draws. The 1/*k* bound
  holds for the uniform matched distribution only, and says nothing about the
  original task distribution, a team vote, persistent state, tools that reveal
  hidden state, or whether an agent uses its messages.
- "Visible" means the text passed to the check. If an agent receives anything
  else (a system prompt, tool output, earlier turns), it has to be included,
  or the check covers less than it appears to.
- The shortcut replay is exploratory and post hoc, on one arm of one run of one
  generated task family.
- The audit is a set of checks, not a proof. A passing audit means no check
  confirmed a failure at the sample size audited.

## Reproduction

From a clone, with no API key:

```bash
uv run python -m studies.matched_inputs           # the saved example and the venue_choice control
uv run python -m studies.matched_inputs --check   # recomputes results.json and compares
uv run grapevine audit venue_choice --n 200       # the audit figures above
```

The SILO-BENCH counts need the upstream checkout; nothing is downloaded for you:

```bash
git clone https://github.com/jwyjohn/acl26-silo-bench
git -C acl26-silo-bench checkout e74127782ed1c42fff474249961f022c063d76f2
uv run python -m studies.matched_inputs.silo acl26-silo-bench        # I-04
uv run python -m studies.matched_inputs.silo_vote acl26-silo-bench   # I-03
```

and compare with `silo_results.json` and `silo_vote_results.json` in
`studies/matched_inputs/`. The I-03 script imports two upstream modules, after
checking their digests.

## References

- Goyal, Y., Khot, T., Summers-Stay, D., Batra, D., & Parikh, D. (2017).
  Making the V in VQA Matter: Elevating the Role of Image Understanding in
  Visual Question Answering. arXiv:1612.00837 (v3).
- Gururangan, S., Swayamdipta, S., Levy, O., Schwartz, R., Bowman, S. R., &
  Smith, N. A. (2018). Annotation Artifacts in Natural Language Inference Data.
  arXiv:1803.02324.
- Poliak, A., Naradowsky, J., Haldar, A., Rudinger, R., & Van Durme, B. (2018).
  Hypothesis Only Baselines in Natural Language Inference. arXiv:1805.01042.
- Stasser, G., & Titus, W. (1985). Pooling of unshared information in group
  decision making: Biased information sampling during discussion. *Journal of
  Personality and Social Psychology*, 48(6), 1467–1478.
  doi:10.1037/0022-3514.48.6.1467.
- Zhang et al. (2026). Silo-Bench: A Scalable Environment for Evaluating
  Distributed Coordination in Multi-Agent LLM Systems. arXiv:2603.01045.
  Code: github.com/jwyjohn/acl26-silo-bench at the commit above.

## How this was made

The matched-input helper, the replays, the SILO-BENCH checks and the drafts of
this note were written by an AI coding assistant (Claude, in Claude Code) at
the author's direction, under the repository's working rules: no number
without a committed source, and no model calls or paid runs for this release.
The author is responsible for reviewing it before it is published.
