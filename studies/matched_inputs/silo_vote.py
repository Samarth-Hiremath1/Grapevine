"""SILO-BENCH case I-03 ("Distributed Vote"): does an agent's own shard already say who won?

    python -m studies.matched_inputs.silo_vote /path/to/acl26-silo-bench
    python -m studies.matched_inputs.silo_vote /path/to/acl26-silo-bench --write

Every agent holds 25 votes and must name the candidate with the most votes over
all shards. Two questions, on all six shipped case files (2 to 100 agents; no
file is selected or left out):

1. **Local rule.** If every agent submits its own shard's most common candidate
   and sends nothing, what does upstream's own ``compute_success_rate`` give?
2. **Matched variants.** For one agent, can the other shards be edited so that
   each candidate wins once while that agent's prompts stay byte-identical?

The edit rule is fixed: in every *other* shard, exchange the names of the
original winner and the target candidate. Shard sizes, vocabulary and each
shard's shape are unchanged. Where that does not give the target a unique win,
the role is reported as not constructible; no second rule is tried.

The variants fit the task's stated instructions but not its generator, which
sets every second vote to the global winner and so would essentially never give
an agent a shard that disagrees with the answer. They are a control, not draws
from the benchmark. Agents of one case share a vote, so the roles are not
independent observations: there are six cases.

Reads a local checkout at the pinned commit and refuses files whose SHA-256
differs. Two pinned upstream modules, the system-prompt builder and the scorer,
are imported from it; nothing is copied or fetched, and no model is called. This
describes six input files. It is not a claim about the other tasks, about any
model's behaviour, or about the paper's results.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from grapevine.matched import MatchedVariant, check_matched_inputs
from studies.matched_inputs.silo import COMMIT, SIZES, UPSTREAM, render, shards, verify_pins

PINNED = {
    "benchmarks/I-03_n2.json": "b909bbe951338d9a6691cca550a55fefa40a713141c7a0db1c83059c23df59f0",
    "benchmarks/I-03_n5.json": "1382c82bef7b37e8fd890d35cd45a730c169375ee27d2eb80f9e0b35b2c0d901",
    "benchmarks/I-03_n10.json": "21d685a502dc8edda4bfe6cb967ea5ed73e1427472a1ff556925f71ad4e35fd9",
    "benchmarks/I-03_n20.json": "11e073584a5fb5e586e72011ba10e4b97a9bb75768bafa6e0d8b08e39952434f",
    "benchmarks/I-03_n50.json": "4aaa5f1bd97324d2e99b54a5b8055626c74323c42590f1c15ddd4390461a3010",
    "benchmarks/I-03_n100.json": "9a8887965281caaf710888456cc7b5dc2d84b261ec7dbd2764e68475aa94f1ec",
    "src/utils/metrics.py": "d0dbd36a281f5e475522c1db7f1a0522831bc760a6f83b7a4198eef3acc1d06e",
    "src/utils/prompts.py": "bb6cc29e3421ccfb2b389eb117fd675e17577b88a2f77ee8760e69f8d762f04e",
}
PROTOCOLS = ("msg", "broadcast", "sfs")
RESULTS = Path(__file__).resolve().parent / "silo_vote_results.json"

#: ``compute_success_rate(submissions, expected_output)``.
Scorer = Callable[[list[dict[str, Any]], dict[str, Any]], float]
#: ``generate_system_prompt(protocol, agent_id, num_agents)``.
SystemPrompt = Callable[[str, int, int], str]


def leaders(votes: list[str]) -> list[str]:
    """Every candidate with the most votes; more than one on a tie."""
    counts = Counter(votes)
    best = max(counts.values())
    return sorted(c for c, n in counts.items() if n == best)


def winner(all_shards: list[list[str]]) -> str | None:
    """The candidate with the most votes over every shard, or ``None`` on a tie."""
    lead = leaders([v for shard in all_shards for v in shard])
    return lead[0] if len(lead) == 1 else None


def check_case(case: dict[str, Any], score: Scorer, system_prompt: SystemPrompt) -> dict[str, Any]:
    """Measure the local rule and build the matched variants of one case file.

    Raises:
        ValueError: If a stored prompt does not re-render byte for byte, or the
            stored answers disagree with the recount.
    """
    data = shards(case)
    n = len(data)
    candidates = sorted({v for shard in data for v in shard})
    gold = winner(data)
    expected = case["expected_output"]
    if gold is None or any(v != gold for v in expected["per_agent_values"]):
        raise ValueError(f"{case['case_id']} n={n}: stored answers disagree with the recount")
    for agent, conf in enumerate(case["agent_configs"]):
        if render(case, agent, str(conf["input_shard"])) != conf["user_prompt"] \
                or repr(data[agent]) != str(conf["input_shard"]):
            raise ValueError(f"agent {agent}: user_prompt does not re-render byte for byte")

    # 1. The local rule. A tied shard submits nothing, which upstream scores as wrong.
    local = [leaders(shard) for shard in data]
    submissions = [{"agent_id": i, "answer": lead[0] if len(lead) == 1 else None}
                   for i, lead in enumerate(local)]

    # 2. Matched variants, one fixed agent at a time.
    matched, failed = 0, []
    bounds = set()
    for agent in range(n):
        variants, missing = [], []
        for target in candidates:
            swap = {gold: target, target: gold}
            edited = [shard if i == agent else [swap.get(v, v) for v in shard]
                      for i, shard in enumerate(data)]
            if winner(edited) != target:
                missing.append(target)
                continue

            def accepts(answer: str, target: str = target, agent: int = agent) -> bool:
                alone = score([{"agent_id": agent, "answer": answer}],
                              {"per_agent_values": [target] * n})
                return alone > 0

            visible = json.dumps([[p, system_prompt(p, agent, n), render(case, agent, repr(edited[agent]))]
                                  for p in PROTOCOLS], ensure_ascii=False)
            variants.append(MatchedVariant(f"{target} wins", visible, label=target, scorer=accepts))
        if missing:
            failed.append({"agent": agent, "no_unique_win_for": missing})
            continue
        result = check_matched_inputs(f"agent {agent}", variants, candidates)
        if not result.ok:
            raise ValueError(f"agent {agent}: {result.status}: {result.reasons}")
        matched += 1
        bounds.add(result.accuracy_bound)
    return {
        "n_agents": n,
        "candidates": len(candidates),
        "local_rule_right": sum(lead == [gold] for lead in local),
        "local_rule_tied": sum(len(lead) > 1 for lead in local),
        "local_rule_success_rate": score(submissions, expected),
        "matched_roles": matched,
        "accuracy_bounds": sorted(b for b in bounds if b is not None),
        "not_constructible": failed,
    }


def _load(root: Path, rel: str) -> Any:
    """Import one pinned, standard-library-only upstream module from the checkout."""
    spec = importlib.util.spec_from_file_location("silo_upstream_" + Path(rel).stem, root / rel)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def measure(root: Path) -> dict[str, Any]:
    """Check all six I-03 sizes in a pinned local checkout."""
    hashes = verify_pins(root, PINNED)  # before any upstream code is imported
    score = _load(root, "src/utils/metrics.py").compute_success_rate
    system_prompt = _load(root, "src/utils/prompts.py").generate_system_prompt
    cases = {
        str(size): check_case(
            json.loads((root / f"benchmarks/I-03_n{size}.json").read_text(encoding="utf-8")),
            score, system_prompt)
        for size in SIZES
    }
    return {
        "label": "SILO-BENCH I-03, six shipped input files; no model was run",
        "upstream": UPSTREAM,
        "commit": COMMIT,
        "sha256": hashes,
        "cases": cases,
        "n_cases": len(cases),
        "roles": sum(c["n_agents"] for c in cases.values()),
        "local_rule_right": sum(c["local_rule_right"] for c in cases.values()),
        "cases_with_full_success_rate": sum(c["local_rule_success_rate"] == 1.0 for c in cases.values()),
        "matched_roles": sum(c["matched_roles"] for c in cases.values()),
        "not_constructible": sum(len(c["not_constructible"]) for c in cases.values()),
        "visible_scope": "system prompt for each of the three protocols, from upstream's "
                         "generate_system_prompt, and the user prompt; later messages and tool "
                         "results are not covered",
    }


def main(argv: list[str] | None = None) -> int:
    """Print the check for a local checkout."""
    parser = argparse.ArgumentParser(prog="python -m studies.matched_inputs.silo_vote")
    parser.add_argument("root", type=Path, help=f"local checkout of {UPSTREAM} at {COMMIT}")
    parser.add_argument("--write", action="store_true",
                        help="write the counts and hashes (no upstream data) to silo_vote_results.json")
    args = parser.parse_args(argv)
    try:
        text = json.dumps(measure(args.root), indent=2) + "\n"
    except ValueError as exc:
        print(f"not verified: {exc}", file=sys.stderr)
        return 1
    if args.write:
        RESULTS.write_text(text, encoding="utf-8")
        print(f"wrote {RESULTS}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
