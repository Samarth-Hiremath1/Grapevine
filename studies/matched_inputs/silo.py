"""SILO-BENCH case I-04 ("Any Match") as matched pairs: an illustration of Boolean OR.

    python -m studies.matched_inputs.silo /path/to/acl26-silo-bench
    python -m studies.matched_inputs.silo /path/to/acl26-silo-bench --write   # silo_results.json

Reads a local checkout of the upstream repository at the pinned commit below;
nothing from it is copied into this repository, and nothing is fetched. The six
files are refused unless their SHA-256 digests match the pinned ones.

For each team size and each fixed agent, the agent's initial user prompt is
re-rendered from the case's ``task_description`` template with that agent's id
and shard, and byte-checked against the file's ``user_prompt``. Whether any
shard contains ``ERROR`` is recomputed from the shards. When the target's own
shard has no ``ERROR``, one *other* shard is edited -- its sole ``ERROR`` line
removed, or an ``ERROR`` line added -- and the check confirms a changed hidden
input, a byte-identical target prompt and the opposite answer, using
:func:`grapevine.check_matched_inputs`. When the target itself holds ``ERROR``,
the answer is already fixed by its own input, and the role is reported as
locally decisive.

Scope of prompt verification: the user prompt is re-rendered and compared byte
for byte. The system prompt is not rendered here: upstream generates it at run
time from the protocol, the agent id and the team size alone
(``src/utils/prompts.py``, ``generate_system_prompt``, at the pinned commit), and
all three are held fixed. Tools and later messages are not covered.

This illustrates that an OR over shards is undetermined from any shard that
lacks the pattern. It is not a score on the paper's results and not a claim
that the benchmark is flawed.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from grapevine.matched import MatchedVariant, check_matched_inputs

UPSTREAM = "https://github.com/jwyjohn/acl26-silo-bench"
COMMIT = "e74127782ed1c42fff474249961f022c063d76f2"
SIZES = (2, 5, 10, 20, 50, 100)
PINNED = {
    "benchmarks/I-04_n2.json": "d0dbefeb0df4d0f8616ca63b2b7bf5a700ea860098d2aadf702cbd1a31a2e10c",
    "benchmarks/I-04_n5.json": "ee08c63230932b0c5ae7bc027ae60dafff72514027a543ea01f46b3353bb87ad",
    "benchmarks/I-04_n10.json": "ee0533e8fa45668c52187bef7b306f4f00850a59dce13efb373143a7540b538a",
    "benchmarks/I-04_n20.json": "5b3e5b504a2f48ed7221018a6e8b198a0ce6a516774c0bc927aa95abee1c3472",
    "benchmarks/I-04_n50.json": "f077bdff75cc92b38f05cab7a31318987394b34995dda46869a687cdb11b1b4b",
    "benchmarks/I-04_n100.json": "7774f0dc460beeef9dd1b389c6f5889567cf254c25adf8921a841fbe8449e4fc",
}
PATTERN = "ERROR"
ADDED = "ERROR: added by the matched-input check"
RESULTS = Path(__file__).resolve().parent / "silo_results.json"


def render(case: dict[str, Any], agent_id: int, shard: str) -> str:
    """The initial user prompt for one agent, from the case template."""
    return str(case["task_description"]).replace("{agent_id}", str(agent_id)).replace(
        "{input_shard}", shard)


def shards(case: dict[str, Any]) -> list[list[str]]:
    """Every agent's shard: a list, or a string literal parsed without evaluating code."""
    out = []
    for conf in case["agent_configs"]:
        raw = conf["input_shard"]
        value = ast.literal_eval(raw) if isinstance(raw, str) else raw
        if not isinstance(value, list) or not all(isinstance(s, str) for s in value):
            raise ValueError(f"agent {conf['agent_id']}: shard is not a list of strings")
        out.append(value)
    return out


def any_match(all_shards: list[list[str]]) -> bool:
    """The case's answer: does any string in any shard contain the pattern."""
    return any(PATTERN in s for shard in all_shards for s in shard)


def _visible(case: dict[str, Any], agent: int, shard: list[str], protocol: str) -> str:
    n = len(case["agent_configs"])
    return json.dumps([["system inputs", protocol, agent, n],
                       ["user", render(case, agent, repr(shard))]], ensure_ascii=False)


def check_case(case: dict[str, Any], protocol: str = "msg") -> dict[str, Any]:
    """Build and check one matched pair per non-decisive role of one case file.

    Raises:
        ValueError: If a stored prompt does not re-render byte for byte, or the
            stored per-agent answers disagree with the recomputation.
    """
    data = shards(case)
    n = len(data)
    answer = any_match(data)
    stored = case["expected_output"]["per_agent_values"]
    if any(bool(v) != answer for v in stored):
        raise ValueError(f"{case['case_id']} n={n}: stored answers disagree with the recomputation")
    rows: dict[str, Any] = {"n_agents": n, "answer": answer, "pairs": 0, "locally_decisive": 0,
                            "prompt_bytes_verified": 0, "not_constructible": []}
    for agent, conf in enumerate(case["agent_configs"]):
        stored_shard = conf["input_shard"]
        as_text = stored_shard if isinstance(stored_shard, str) else repr(stored_shard)
        if render(case, agent, as_text) != conf["user_prompt"]:
            raise ValueError(f"agent {agent}: user_prompt does not re-render byte for byte")
        if repr(data[agent]) != as_text:
            raise ValueError(f"agent {agent}: shard does not round-trip")
        rows["prompt_bytes_verified"] += 1
        if any(PATTERN in s for s in data[agent]):
            rows["locally_decisive"] += 1
            continue
        edited = [list(s) for s in data]
        hits = [(j, k) for j, shard in enumerate(data) for k, s in enumerate(shard) if PATTERN in s]
        if not hits:
            other = (agent + 1) % n
            edited[other].append(ADDED)
        elif len(hits) == 1:
            j, k = hits[0]
            del edited[j][k]
        else:
            rows["not_constructible"].append({"agent": agent, "reason": "more than one ERROR line"})
            continue
        flipped = any_match(edited)
        assert flipped != answer
        assert edited != data and edited[agent] == data[agent]
        result = check_matched_inputs(
            f"agent {agent}",
            [MatchedVariant("original", _visible(case, agent, data[agent], protocol), label=str(answer)),
             MatchedVariant("edited", _visible(case, agent, edited[agent], protocol), label=str(flipped))],
            ["True", "False"],
        )
        if not result.ok:
            raise ValueError(f"agent {agent}: {result.status}: {result.reasons}")
        rows["pairs"] += 1
    return rows


def verify_pins(root: Path, pinned: dict[str, str] = PINNED) -> dict[str, str]:
    """SHA-256 of each pinned file.

    Raises:
        ValueError: If a file is missing or its digest differs from the pin.
    """
    found = {}
    for rel, digest in pinned.items():
        path = root / rel
        if not path.is_file():
            raise ValueError(f"{path} is missing: check out {UPSTREAM} at {COMMIT}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError(f"{rel}: sha256 {actual} is not the pinned {digest}")
        found[rel] = actual
    return found


def measure(root: Path) -> dict[str, Any]:
    """Check all six I-04 sizes in a pinned local checkout."""
    hashes = verify_pins(root)
    cases = {}
    for size in SIZES:
        case = json.loads((root / f"benchmarks/I-04_n{size}.json").read_text(encoding="utf-8"))
        cases[str(size)] = check_case(case)
    return {
        "label": "illustration of Boolean OR on SILO-BENCH I-04; not a score, not a flaw claim",
        "upstream": UPSTREAM,
        "commit": COMMIT,
        "sha256": hashes,
        "cases": cases,
        "roles": sum(c["n_agents"] for c in cases.values()),
        "pairs": sum(c["pairs"] for c in cases.values()),
        "locally_decisive": sum(c["locally_decisive"] for c in cases.values()),
        "prompt_scope": "user prompt re-rendered and byte-compared; system prompt inputs "
                        "(protocol, agent id, team size) held fixed, not rendered",
    }


def main(argv: list[str] | None = None) -> int:
    """Print the check for a local checkout."""
    parser = argparse.ArgumentParser(prog="python -m studies.matched_inputs.silo")
    parser.add_argument("root", type=Path, help=f"local checkout of {UPSTREAM} at {COMMIT}")
    parser.add_argument("--write", action="store_true",
                        help="write the counts and hashes (no upstream data) to silo_results.json")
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
