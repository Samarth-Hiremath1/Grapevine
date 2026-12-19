"""The order probes: first- and last-named options, in the private and shared blocks.

Reported in a review (``docs/audit.md``, A4): putting the notes that name the gold option first
in every agent's block made "answer with the venue in my first note" right on
every view, and no check changed status (``docs/audit-battery.md``).
"""

from __future__ import annotations

import random
from dataclasses import replace

import pytest
from fixtures.flawed_envs import CLEAN_CONTROL, ControlEnv

from grapevine import audit
from grapevine.audit.solvers import ORDER_SOLVERS, leaders_of, mention_order
from grapevine.envs.venue_choice import VenueChoice
from grapevine.protocol import AgentView, DistributedTask, InfoUnit

OPTIONS = ["Alpha", "Bravo", "Delta"]


def _view(private: list[str], shared: list[str] | None = None) -> AgentView:
    def units(texts: list[str], tag: str) -> tuple[InfoUnit, ...]:
        return tuple(InfoUnit(f"{tag}{i}", t, None) for i, t in enumerate(texts))

    return AgentView(agent_id=0, shared=units(shared or [], "s"), private=units(private, "p"))


class GoldNotesFirst(VenueChoice):
    """``venue_choice`` with each agent's notes about the gold venue moved to the top."""

    def generate(self, seed: int) -> DistributedTask:
        task = super().generate(seed)
        views = tuple(
            replace(v, private=tuple(sorted(v.private, key=lambda u: task.gold_answer not in u.text)))
            for v in task.views
        )
        return replace(task, views=views)


class TestTheReportedDefect:
    def test_the_first_note_gives_the_answer_and_the_audit_now_fails(self) -> None:
        def right(env: VenueChoice) -> int:
            total = 0
            for seed in range(200):
                task = env.generate(seed)
                for v in task.views:
                    named = [o for o in task.answer_space if o in v.private[0].text]
                    total += named == [task.gold_answer]
            return total

        assert (right(VenueChoice()), right(GoldNotesFirst())) == (147, 600)
        clean = audit(VenueChoice(), n_tasks=200, seed=0)
        flawed = audit(GoldNotesFirst(), n_tasks=200, seed=0)
        assert (clean.outcome, flawed.outcome) == ("no_failure", "fail")
        assert set(flawed.flagged_checks) == {"solo_solvability", "shortcuts"}
        reliable = {r["name"] for r in flawed.get("solo_solvability").detail["probes"]
                    if r["never_wrong_when_committed"]}
        assert reliable == {f"first_named_private[agent {i}]" for i in range(3)}

    def test_the_order_blind_probes_do_not_move(self) -> None:
        """Only order changed, so every order-blind probe scores exactly what it did."""
        def scores(env: VenueChoice) -> dict[str, float]:
            rows = audit(env, n_tasks=200, seed=0, only=["solo_solvability"]).get("solo_solvability").detail["probes"]
            return {r["name"]: r["accuracy"] for r in rows if r["probe"] not in ORDER_SOLVERS}

        assert scores(VenueChoice()) == scores(GoldNotesFirst())


class TestDecisionRules:
    def test_a_partial_order_leak_is_statistical_not_a_reliable_rule(self) -> None:
        env = ControlEnv(gold_notes_position="first_half")
        card = audit(env, n_tasks=200, seed=0)
        assert card.get("solo_solvability").status.value == "measured"
        assert card.get("shortcuts").status.value == "fail"

    def test_shortcuts_counts_each_task_once(self) -> None:
        """Three roles share a task, so they are not three trials."""
        rows = audit(CLEAN_CONTROL, n_tasks=40, seed=0).get("shortcuts").detail["shortcuts"]
        assert {r["name"] for r in rows} >= set(ORDER_SOLVERS)
        assert {r["n"] for r in rows} == {40}

    def test_alpha_is_divided_over_the_enlarged_families(self) -> None:
        card = audit(CLEAN_CONTROL, n_tasks=40, seed=0)
        assert card.get("solo_solvability").detail["alpha_per_probe"] == pytest.approx(0.05 / 30)
        assert card.get("shortcuts").detail["alpha_per_probe"] == pytest.approx(0.05 / 9)

    @pytest.mark.parametrize("seed", [0, 20_000, 40_000])
    def test_shuffled_environments_have_no_reliable_order_rule(self, seed: int) -> None:
        for env in (CLEAN_CONTROL, VenueChoice()):
            card = audit(env, n_tasks=200, seed=seed)
            assert card.get("solo_solvability").status.value == "measured"

    def test_a_known_miss_gold_named_second(self) -> None:
        """Documented limit: the probes read the two ends, so a middle position passes.

        If this starts failing because the battery improved, update
        ``docs/audit-battery.md``, which tells readers about the miss.
        """
        env = ControlEnv(gold_notes_position="second")
        tasks = [env.generate(s) for s in range(200)]
        second = [mention_order("\n".join(u.text for u in t.views[0].private), t.answer_space)[1]
                  for t in tasks]
        assert second == [[t.gold_answer] for t in tasks]
        assert audit(env, n_tasks=200, seed=0).outcome == "no_failure"


class TestReadingNames:
    def test_first_and_last_follow_the_rendered_order(self) -> None:
        view = _view(["Bravo came up.", "Nothing here.", "Delta beats Alpha."], ["Alpha.", "Delta."])
        assert {n: leaders_of(s, view, OPTIONS) for n, s in ORDER_SOLVERS.items()} == {
            "first_named_private": ["Bravo"], "last_named_private": ["Alpha"],
            "first_named_shared": ["Alpha"], "last_named_shared": ["Delta"],
        }

    def test_a_block_that_names_nobody_ties_every_option(self) -> None:
        for view in (_view(["No names."]), _view([])):
            for solver in ORDER_SOLVERS.values():
                assert leaders_of(solver, view, OPTIONS) == OPTIONS

    def test_overlapping_names_read_as_the_longest(self) -> None:
        options = ["Hill", "Rose Hill", "Rose"]
        assert mention_order("Rose Hill, then Rose.", options) == [["Rose Hill"], ["Rose"]]
        assert mention_order("uphill prose", options) == []

    def test_options_differing_only_in_case_stay_tied(self) -> None:
        assert mention_order("alpha", ["Alpha", "ALPHA", "Bravo"]) == [["Alpha", "ALPHA"]]
        view = _view(["alpha"])
        tied = leaders_of(ORDER_SOLVERS["first_named_private"], view, ["Alpha", "ALPHA", "Bravo"])
        assert tied == ["Alpha", "ALPHA"]

    def test_names_with_regex_characters(self) -> None:
        assert mention_order("Plan (A+) wins", ["(A+)", "B"]) == [["(A+)"]]

    def test_the_solvers_never_see_gold_or_unit_annotations(self) -> None:
        """Stripping ``supports``, ids and weights cannot change an answer."""
        task = GoldNotesFirst().generate(0)
        for view in task.views:
            bare = AgentView(agent_id=view.agent_id,
                             shared=tuple(InfoUnit(f"x{i}", u.text, None) for i, u in enumerate(view.shared)),
                             private=tuple(InfoUnit(f"y{i}", u.text, None) for i, u in enumerate(view.private)))
            for solver in ORDER_SOLVERS.values():
                assert solver(view, task.answer_space, random.Random(0)) == \
                    solver(bare, task.answer_space, random.Random(0))
