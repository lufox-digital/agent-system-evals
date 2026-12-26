"""A stored result names the former organisation, a new one the current name.

Both mean the same skills. The first case is a recorded result of this
repository, so the test reads what a comparison really meets.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import fleets  # noqa: E402
import skill_names  # noqa: E402

RECORDED = ROOT / "experiments" / "CON-TYPO3-EXTBASE-001-20260821-152044.json"


def load(name: str):
    loader = importlib.machinery.SourceFileLoader(
        name.replace("-", "_"), str(ROOT / "scripts" / name)
    )
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader(loader.name, loader)
    )
    loader.exec_module(module)
    return module


def recorded() -> dict:
    return json.loads(RECORDED.read_text())["inline"]["arms"]["nr"]["snapshot"]


def renamed(snapshot: dict) -> dict:
    """The same run as a new record writes it: other name, other digest."""
    text = json.dumps(snapshot).replace("netresearch/", "lufox-digital/")
    return {**json.loads(text), "provision_digest": "recorded-after-the-rename"}


def test_the_recorded_result_still_carries_the_former_name():
    """Without it the cases below would compare a name with itself."""
    assert all(e.startswith("netresearch/") for e in recorded()["fleet_requested"])


def test_an_old_and_a_new_result_with_the_same_skills_are_one_stack(capsys):
    compare = load("compare")
    old, new = recorded(), renamed(recorded())
    with pytest.raises(SystemExit) as refusal:
        compare.check_comparable(old, new)
    assert refusal.value.code == 2
    assert "same provision digest" in capsys.readouterr().err
    compare.check_comparable(old, new, placebo=True)


def test_analyze_refuses_an_old_and_a_new_result_with_the_same_skills():
    """Read as two fleets, they would report an effect where nothing changed."""
    analyze = load("analyze")
    old, new = recorded(), renamed(recorded())
    with pytest.raises(SystemExit, match="same provision digest"):
        analyze.check_comparable(old, new, variable="fleet", label="old vs new")
    new["provision"]["skills"][0] += "-moved"
    analyze.check_comparable(old, new, variable="fleet", label="old vs new")


def test_another_commit_is_still_another_stack(capsys):
    compare = load("compare")
    old, new = recorded(), renamed(recorded())
    skills = new["provision"]["skills"]
    skills[0] = skills[0] + "-moved"
    compare.check_comparable(old, new)
    with pytest.raises(SystemExit):
        compare.check_comparable(old, new, placebo=True)
    assert "different provision digests" in capsys.readouterr().err


def test_the_census_puts_an_old_result_into_the_arm_of_its_fleet():
    census = load("invocation-census")
    former = [
        entry.replace("lufox-digital/", "netresearch/")
        for entry in fleets.skill_refs("nr")
    ]
    assert former != fleets.skill_refs("nr")
    assert census.arm_name({"fleet": "nr", "fleet_requested": former}) == "nr"
    moved = [former[0].split("@")[0] + "@v0.0.1", *former[1:]]
    assert census.arm_name({"fleet": "nr", "fleet_requested": moved}) == "nr@v0.0.1"


def test_a_decision_under_the_former_name_still_counts():
    check = load("contamination-check")
    owners = {key[1].split("/")[0] for key in check.case_decisions()}
    assert owners == {"lufox-digital"}
    assert {repo.split("/")[0] for repo, _ in check.fleet_skills("nr")} <= owners


def test_the_scan_loads_the_address_that_the_run_uses(monkeypatch, capsys):
    """Harbor gets the manifest's spelling, so another address proves nothing."""
    check = load("contamination-check")
    case, _, ref, path, marker = next(iter(check.case_decisions()))
    former = "netresearch/typo3-testing-skill"
    skill = skill_names.current(former)
    fetched = []

    def fetch(repo, ref):
        fetched.append(repo)
        return [(path, f"a line with {marker}")]

    monkeypatch.setattr(check, "fleet_skills", lambda name: [(former, ref)])
    monkeypatch.setattr(check, "fetch_skill", fetch)
    monkeypatch.setattr(check, "case_markers", lambda: {case: [marker]})
    monkeypatch.setattr(
        check, "case_decisions", lambda: {(case, skill, ref, path, marker): "judged"}
    )
    monkeypatch.setattr(sys, "argv", ["contamination-check"])
    assert not check.main()
    assert fetched == [former]


def test_two_jobs_of_one_arm_still_need_the_same_task(capsys):
    """Equal skills admit a pair to one arm; another task keeps it out."""
    compare = load("compare")
    old, new = recorded(), renamed(recorded())
    compare.check_comparable(old, new, placebo=True, quiet=True)
    new["comparison"]["task_digest"] = "another task"
    with pytest.raises(SystemExit):
        compare.check_comparable(old, new, placebo=True, quiet=True)
    assert "task_digest" in capsys.readouterr().err


@pytest.mark.parametrize(
    "name",
    [
        "org/a-skill@v1",
        "x-netresearch/a-skill",
        "netresearch-x/a-skill",
        "a@/cache/skills/gitlab.example/netresearch/a-skill/abc",
        "org/a-skill@experiment/github.com/netresearch/fix",
        "org/a-skill@netresearch/fix",
    ],
)
def test_other_names_stay_as_they_are(name):
    assert skill_names.current(name) == name
