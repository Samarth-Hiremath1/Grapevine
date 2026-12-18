"""The pre-registered analysis for the ``hidden_profile_v2`` eval.

    python -m studies.v2_eval.analyze studies/v2_eval/runs/<primary-run>

This is the script the pre-registration names, committed before any data
exists. It is run once on the primary run, and whatever it prints is the
result.

It refuses four things, by raising rather than warning:

* a run containing synthetic episodes (``CLAUDE.md`` rule 2: a results table
  containing one must fail to build);
* a pilot run (a pilot checks the plumbing and the truncation rate; it is not a
  result);
* an incomplete run presented as complete. An incomplete primary run can still
  be analysed with ``--incomplete``, and the output says so in its first line;
* rows that do not form the pre-registered grid exactly: a duplicate
  model x condition x objective x seed, a task id that does not match its seed or
  is not a design seed, a model or cell outside the grid, a missing cell, or
  fewer rows than the manifest records (added in v0.3, before any row is
  indexed; the scoring rule is unchanged).

``--check`` recomputes the results in memory and compares them byte for byte
with the committed ``results.json`` and ``results.md``, writing nothing.

Per cell it reports accuracy with an exact Clopper-Pearson interval, parse
failures, truncations and decoy choices. Then the seven pre-registered paired
contrasts per model, aligned by task id, each with a paired-bootstrap 95%
interval and a Bonferroni-adjusted interval for the family of seven.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from grapevine.experiments.analysis import bootstrap_ci, clopper_pearson
from studies.v2_eval.design import CELLS, DESIGN

#: The pre-registered contrasts, as (label, cell a, cell b), read as a - b.
CONTRASTS: tuple[tuple[str, tuple[str, str], tuple[str, str]], ...] = (
    ("objective effect, full_info", ("full_info", "stated"), ("full_info", "unstated")),
    ("objective effect, no_communication",
     ("no_communication", "stated"), ("no_communication", "unstated")),
    ("objective effect, communication",
     ("communication", "stated"), ("communication", "unstated")),
    ("communication - no_communication, stated",
     ("communication", "stated"), ("no_communication", "stated")),
    ("full_info - communication, stated", ("full_info", "stated"), ("communication", "stated")),
    ("communication - no_communication, unstated",
     ("communication", "unstated"), ("no_communication", "unstated")),
    ("full_info - communication, unstated",
     ("full_info", "unstated"), ("communication", "unstated")),
)


class SyntheticDataError(ValueError):
    """Raised when a results table would include a synthetic episode."""


def load_run(run_dir: Path, *, allow_incomplete: bool = False) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load a run, refusing anything that must not become a result.

    Raises:
        SyntheticDataError: If the run is synthetic.
        ValueError: If it is a pilot, or incomplete without ``allow_incomplete``.
    """
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("synthetic"):
        raise SyntheticDataError(
            f"{run_dir.name} is synthetic (scripted client). A results table containing a "
            "synthetic episode must not be built (CLAUDE.md rule 2)."
        )
    if manifest.get("phase") != "primary":
        raise ValueError(
            f"{run_dir.name} is a {manifest.get('phase')} run. A pilot checks the plumbing; "
            "only the primary run is analysed as a result."
        )
    if not manifest.get("complete") and not allow_incomplete:
        raise ValueError(
            f"{run_dir.name} is incomplete ({manifest.get('episodes_completed')}/"
            f"{manifest.get('episodes_expected')} episodes; stopped: "
            f"{manifest.get('stopped_early')}). Pass --incomplete to analyse it as such."
        )
    episodes = [
        json.loads(line)
        for line in (run_dir / "episodes.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return manifest, episodes


def cell_summary(episodes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Accuracy and failure counts for one cell."""
    n = len(episodes)
    k = sum(bool(e["correct"]) for e in episodes)
    lo, hi = clopper_pearson(k, n) if n else (float("nan"), float("nan"))
    return {
        "n": n,
        "correct": k,
        "accuracy": k / n if n else float("nan"),
        "ci95": [lo, hi],
        "parse_failures": sum(bool(e["parse_failure"]) for e in episodes),
        "truncated": sum(bool(e["truncated"]) for e in episodes),
        "chose_decoy": sum(e["answer"] == e["decoy"] for e in episodes),
        "ties": sum(bool(e.get("tie")) for e in episodes),
    }


def paired_contrast(
    a: Mapping[str, Mapping[str, Any]],
    b: Mapping[str, Mapping[str, Any]],
    *,
    n_contrasts: int,
) -> dict[str, Any]:
    """Mean paired difference in correctness, aligned by task id.

    Raises:
        ValueError: If the two cells were not run on the same tasks. Positional
            pairing after a dropped episode misaligned pairs in v0
            (``docs/audit.md`` D2); here mismatched task sets are refused.
    """
    if set(a) != set(b):
        raise ValueError(
            f"cells cover different tasks ({len(set(a) ^ set(b))} differ); refusing to pair"
        )
    ids = sorted(a)
    diffs = [float(a[i]["correct"]) - float(b[i]["correct"]) for i in ids]
    mean = sum(diffs) / len(diffs) if diffs else float("nan")
    return {
        "n_paired": len(diffs),
        "mean_difference": mean,
        "ci95": list(bootstrap_ci(
            diffs, n_resamples=DESIGN.bootstrap_resamples, seed=DESIGN.bootstrap_seed
        )),
        "ci_bonferroni": list(bootstrap_ci(
            diffs,
            n_resamples=DESIGN.bootstrap_resamples,
            seed=DESIGN.bootstrap_seed,
            alpha=0.05 / n_contrasts,
        )),
        "bonferroni_family_size": n_contrasts,
    }


def validate_grid(
    manifest: Mapping[str, Any], episodes: Sequence[Mapping[str, Any]], *, allow_incomplete: bool
) -> None:
    """Refuse rows that do not form the unique model x condition x objective x seed grid.

    Raises:
        ValueError: On a duplicate cell, a task id that does not match its seed or
            is not a design seed, a row outside the grid, fewer rows than the
            manifest records, or (unless ``allow_incomplete``) a missing cell.
    """
    models = list(manifest["models"])
    if len(set(models)) != len(models):
        raise ValueError(f"the manifest lists a model twice: {models}")
    seeds = set(DESIGN.seeds("primary"))
    cells = set(CELLS)
    completed = manifest.get("episodes_completed")
    if completed is not None and len(episodes) != completed:
        raise ValueError(
            f"episodes.jsonl has {len(episodes)} rows but the manifest records "
            f"{completed} completed episodes (truncated or padded file)"
        )
    seen: set[tuple[str, str, str, int]] = set()
    for row in episodes:
        cell = (row["condition"], row["objective"])
        if row["model"] not in models or cell not in cells:
            raise ValueError(f"row outside the grid: model {row['model']!r}, cell {cell}")
        if isinstance(row["seed"], bool) or not isinstance(row["seed"], int):
            raise ValueError(f"seed {row['seed']!r} is not an integer")
        if not isinstance(row["correct"], bool):
            raise ValueError(f"correct {row['correct']!r} for {row['task_id']} is not a boolean")
        seed = row["seed"]
        if row["task_id"] != f"hidden_profile_v2-{seed}":
            raise ValueError(f"task id {row['task_id']!r} does not match seed {seed}")
        if seed not in seeds:
            raise ValueError(f"seed {seed} ({row['task_id']}) is not in the design's primary seeds")
        key = (row["model"], cell[0], cell[1], seed)
        if key in seen:
            raise ValueError(f"duplicate row for {key}")
        seen.add(key)
    if not allow_incomplete:
        missing = [(m, c, o, s) for m in models for c, o in CELLS for s in sorted(seeds)
                   if (m, c, o, s) not in seen]
        if missing:
            raise ValueError(f"{len(missing)} grid cells are missing, first {missing[0]}")


def analyze(run_dir: Path, *, allow_incomplete: bool = False) -> dict[str, Any]:
    """Every pre-registered number for one primary run."""
    manifest, episodes = load_run(run_dir, allow_incomplete=allow_incomplete)
    validate_grid(manifest, episodes, allow_incomplete=allow_incomplete)
    result: dict[str, Any] = {
        "run": run_dir.name,
        "complete": manifest.get("complete"),
        "models": manifest["models"],
        "cost_usd": manifest.get("total_cost_usd"),
        "truncated_calls": manifest.get("truncated_calls"),
        "chance": 1.0 / 4,
        "cells": {},
        "contrasts": {},
    }
    for model in manifest["models"]:
        by_cell: dict[tuple[str, str], dict[str, Any]] = {}
        for cell in CELLS:
            rows = [e for e in episodes if e["model"] == model
                    and (e["condition"], e["objective"]) == cell]
            by_cell[cell] = {e["task_id"]: e for e in rows}
            result["cells"].setdefault(model, {})[f"{cell[0]}/{cell[1]}"] = cell_summary(rows)
        result["contrasts"][model] = {
            label: paired_contrast(by_cell[a], by_cell[b], n_contrasts=len(CONTRASTS))
            for label, a, b in CONTRASTS
        }
    return result


def markdown(result: Mapping[str, Any]) -> str:
    """The result as tables."""
    def pct(x: float) -> str:
        return f"{x * 100:.1f}%"

    lines = [f"# hidden_profile_v2 eval: {result['run']}", ""]
    if not result["complete"]:
        lines += ["**INCOMPLETE RUN.** Read every number below as partial.", ""]
    for model in result["models"]:
        lines += [f"## {model}", "", "| Condition | Objective stated | Objective not stated |",
                  "|---|---|---|"]
        for condition in ("full_info", "no_communication", "communication"):
            cells = []
            for objective in ("stated", "unstated"):
                c = result["cells"][model][f"{condition}/{objective}"]
                cells.append(
                    f"{c['correct']}/{c['n']} · {pct(c['accuracy'])} "
                    f"[{pct(c['ci95'][0])}, {pct(c['ci95'][1])}]"
                )
            lines.append(f"| {condition} | {cells[0]} | {cells[1]} |")
        lines += ["", "| Contrast | Mean | 95% | Bonferroni |", "|---|---:|---:|---:|"]
        for label, c in result["contrasts"][model].items():
            lines.append(
                f"| {label} | {c['mean_difference'] * 100:+.1f} | "
                f"[{c['ci95'][0] * 100:+.1f}, {c['ci95'][1] * 100:+.1f}] | "
                f"[{c['ci_bonferroni'][0] * 100:+.1f}, {c['ci_bonferroni'][1] * 100:+.1f}] |"
            )
        lines.append("")
    return "\n".join(lines)


def check(run_dir: Path) -> list[str]:
    """Recompute a committed run's results in memory and compare them with the files.

    Writes nothing.

    Returns:
        The names of committed files that differ from the recomputation; empty
        when both match byte for byte.
    """
    result = analyze(run_dir)
    fresh = {
        "results.json": json.dumps(result, indent=2) + "\n",
        "results.md": markdown(result),
    }
    return [name for name, text in fresh.items()
            if (run_dir / name).read_text(encoding="utf-8") != text]


def main(argv: list[str] | None = None) -> int:
    """Analyse one primary run and write ``results.json`` and ``results.md`` into it."""
    parser = argparse.ArgumentParser(prog="python -m studies.v2_eval.analyze")
    parser.add_argument("run_dir")
    parser.add_argument("--incomplete", action="store_true",
                        help="analyse an incomplete run; the output says so")
    parser.add_argument("--check", action="store_true",
                        help="recompute in memory and compare with the committed files")
    args = parser.parse_args(argv)
    run_dir = Path(args.run_dir)
    if args.check:
        differ = check(run_dir)
        for name in differ:
            print(f"{run_dir / name} differs from a fresh analysis")
        if not differ:
            print(f"{run_dir.name}: results.json and results.md recompute byte-identically")
        return 1 if differ else 0
    result = analyze(run_dir, allow_incomplete=args.incomplete)
    (run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    text = markdown(result)
    (run_dir / "results.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
