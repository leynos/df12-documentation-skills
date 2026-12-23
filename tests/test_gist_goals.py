"""Guard section-specific GIST guidance and the worked roadmap shipped to agents."""

import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = "skills/roadmap-doc/SKILL.md"
RULES = "skills/roadmap-doc/references/conventions.md"
GROOM = "skills/roadmap-grooming/SKILL.md"
STEPS = "skills/roadmap-grooming/references/step-construction.md"
TERMS = "skills/terms-of-reference-doc/SKILL.md"
PROMPTS = "skills/terms-of-reference-doc/references/elicitation-protocol.md"
HANDOFF = "skills/terms-of-reference-doc/references/problem-contract.md"

DETECTOR_GATE = (
    "Keep the detector proposal and its source outside committed phases "
    "until `G2` is confirmed and evidence supports the detector idea."
)

CONTRACTS = {
    (AUTHOR, "1. Gather source material"): (
        "A missing ToR never blocks roadmap authoring.",
        "Require evidence linking it to the delay.",
        "Goal sources and provenance",
    ),
    (AUTHOR, "4. Apply the GIST model"): (
        "Cite the goal IDs each phase serves and explain how its idea advances them.",
        "State what evidence would challenge the idea.",
    ),
    (AUTHOR, "6. Review and tighten"): (
        (
            "**Goal coverage.** Resolve every "
            "phase\N{RIGHT SINGLE QUOTATION MARK}s goal references."
        ),
        "Check its idea against success criteria and non-goals.",
        "distinguishing deliberate deferral from missing coverage.",
    ),
    (RULES, "Goal sources and provenance"): (
        "Cite accepted ToR goals by stable ID and identify the source revision.",
        "A draft cannot silently supersede accepted intent.",
        "Without a ToR, reuse explicit goals",
        "label the inference provisional, cite the evidence",
        "flag the gap and continue other work.",
        (
            "Never require a new document, invent approval, or treat implementation "
            "as proof of intent."
        ),
    ),
    (GROOM, "Preserve GIST goals during grooming"): (
        "Goal sources and provenance",
        "A missing ToR never blocks grooming.",
        "Preserve excluded proposals with their sources and decision status.",
        "Preserve valid links and validation evidence.",
        "Flag newly uncovered goals and record deliberate deferrals.",
        "A failed idea leaves the goal open unless evidence settles it.",
        "remap equivalent local references to accepted IDs, retaining the old mapping.",
        "Surface conflicts and preserve disputed work pending resolution.",
    ),
    (GROOM, "6. Grooming cadence and triggers"): (
        "Goal sources change, an idea fails, or a goal loses coverage.",
        "Recheck goal coverage and resolve all goal references.",
    ),
    (STEPS, "Establish the goals before moving work"): (
        (
            "catching more violations (`G2`, provisional). Record both sources in the "
            "preamble."
        ),
    ),
    (STEPS, "Check the resulting phases"): (
        DETECTOR_GATE,
        "If a later accepted ToR names `G1` as `TOR-GOAL-004`",
        "update the consolidation phase reference and retain the mapping.",
        "preserve the proposal pending a scope decision.",
    ),
    (TERMS, "Contract with downstream skills"): ("Give each goal a stable ID.",),
    (TERMS, "Phase 3 — Drafting"): (
        "**Separate goals, measures, and ideas.**",
        "Keep the goal even if that approach fails.",
    ),
    (TERMS, "6.1 Goals"): (
        "The ToR must define the Goals in GIST",
        "Give each goal a stable project-local ID",
        (
            "link each goal to observable success criteria or identify the unresolved "
            "measure."
        ),
        "Never invent a goal to justify scheduled work.",
    ),
    (TERMS, "Relationship to `roadmap-doc`"): (
        "The accepted ToR owns the goal definitions.",
        "The roadmap owns the hypotheses and their sequence.",
    ),
    (PROMPTS, "Goals and non-goals"): (
        "For GIST goals, check existing roadmap goals and their sources first.",
        "If that approach failed, what result would still be worth pursuing?",
    ),
    (PROMPTS, "Success criteria"): (
        "For each goal ID, ask what evidence would demonstrate the outcome",
        "Keep unknown thresholds open.",
    ),
    (HANDOFF, "Reconcile GIST goals at handoff"): (
        "Reuse an existing local ID when the meaning matches.",
        "A plausible inference remains provisional until confirmed.",
        "Record old references where IDs change.",
        "Preserve the work and its provenance while decisions remain open.",
        "Never infer goal achievement from phase completion",
    ),
    ("docs/users-guide.md", "Roadmaps"): ("Both roadmap skills work without a ToR.",),
}


def test_goal_source_order() -> None:
    """Check that the numbered rules distinguish authority from inference."""
    text = (ROOT / RULES).read_text(encoding="utf-8")
    section = text.partition("### Goal sources and provenance\n")[2].partition("\n#")[0]
    rules = re.split(r"^\d+\. ", section, flags=re.MULTILINE)[1:]
    expected = CONTRACTS[RULES, "Goal sources and provenance"][:4]
    for rule, clause in zip(rules, expected, strict=True):
        assert clause in " ".join(rule.split()), f"Misplaced rule: {clause}"


def _check_fallback(path: str, text: str) -> None:
    """Reject explicit prerequisites and automatic approval of inferences."""
    prose = " ".join(text.split())
    prerequisite = (
        r"(?i)\b(?:(?:must have|requires?|wait for) (?:a|an accepted) ToR"
        r"|(?:a|an accepted) ToR is (?:required|mandatory)) before\b"
    )
    for pattern, error in (
        (prerequisite, "ToR prerequisite"),
        (r"(?i)\binferred goals? (?:is|are) accepted", "Implicit approval"),
    ):
        match = re.search(pattern, prose)
        assert not match, f"{path}: {error}: {match[0]}"


@pytest.mark.parametrize("path", [AUTHOR, GROOM, RULES])
@pytest.mark.parametrize(
    ("addition", "error"),
    [
        ("A ToR is required before roadmap authoring.", "ToR prerequisite"),
        ("Wait for an accepted ToR before grooming.", "ToR prerequisite"),
        ("Inferred goals are accepted.", "Implicit approval"),
    ],
)
def test_contradictory_guidance(path: str, addition: str, error: str) -> None:
    """A contradictory instruction must fail even when the real rule survives."""
    text = (ROOT / path).read_text(encoding="utf-8")
    _check_fallback(path, text)
    with pytest.raises(AssertionError, match=error):
        _check_fallback(path, f"{text}\n{addition}")


def test_skill_coverage() -> None:
    """Keep every GIST skill and handoff reference in the contract matrix."""
    missing = {AUTHOR, RULES, GROOM, STEPS, TERMS, PROMPTS, HANDOFF} - {
        path for path, _ in CONTRACTS
    }
    assert not missing, f"Missing contract paths: {sorted(missing)}"


def _check_load(text: str) -> None:
    """Require a portable conventions reference even alongside other paths."""
    absolute = re.search(r"`(?:/|[A-Za-z]:)[^`]*conventions\.md`", text)
    assert not absolute, f"{AUTHOR}: absolute reference {absolute[0]}"
    assert "read `references/conventions.md`" in text, (
        f"{AUTHOR}: missing relative load"
    )


def test_relative_load() -> None:
    """Reject the original host-specific lookup."""
    text = (ROOT / AUTHOR).read_text(encoding="utf-8")
    _check_load(text)
    with pytest.raises(AssertionError, match="absolute reference"):
        _check_load(
            text.replace("`references/", "`/mnt/skills/roadmap-doc/references/")
        )


def _require(text: str, heading: str, clause: str) -> None:
    """Reject missing guidance even if another section repeats it."""
    match = re.search(rf"^#+ {re.escape(heading)}$", text, re.MULTILINE)
    assert match, f"Missing {heading}"
    section = text[match.end() :].partition("\n#")[0]
    assert clause in " ".join(section.split()), f"Missing rule: {clause}"


@pytest.mark.parametrize(
    ("path", "heading", "clause"),
    [(p, h, c) for (p, h), clauses in CONTRACTS.items() for c in clauses],
)
def test_goal_authority_and_fallback(path: str, heading: str, clause: str) -> None:
    """Require each shipped rule and reject its removal or inversion."""
    text = (ROOT / path).read_text(encoding="utf-8")
    _require(text, heading, clause)
    pattern = r"\s+".join(map(re.escape, clause.split()))
    mutation = clause.replace("cannot", "can") if "cannot" in clause else ""
    broken = re.sub(pattern, mutation, text)
    with pytest.raises(AssertionError, match="Missing rule"):
        _require(broken, heading, clause)


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        ("phases until", "phases. Do not wait until"),
        ("confirmed and evidence", "confirmed or evidence"),
    ],
)
def test_detector_requires_both_conditions(original: str, replacement: str) -> None:
    """Reject a reversed gate and a choice between its prerequisites."""
    text = (ROOT / STEPS).read_text(encoding="utf-8")
    heading = "Check the resulting phases"
    _require(text, heading, DETECTOR_GATE)
    broken = re.sub(r"\s+".join(original.split()), replacement, text)
    with pytest.raises(AssertionError, match="Missing rule"):
        _require(broken, heading, DETECTOR_GATE)


@pytest.fixture
def widgetron() -> str:
    """Extract the worked example from the shared conventions."""
    source = (ROOT / RULES).read_text(encoding="utf-8")
    _, marker, example = source.partition("# Widgetron roadmap")
    assert marker, "Missing Widgetron example"
    return example.partition("```")[0]


def _field(intro: str, label: str) -> str:
    """Require a non-empty field on its own line."""
    match = re.search(rf"^{label}:(.*)$", intro, re.MULTILINE)
    assert match, f"Missing or empty {label}"
    assert match[1].strip(), f"Missing or empty {label}"
    return match[1].strip()


def _check_phases(example: str) -> None:
    """Resolve each phase against the accepted ToR definitions."""
    preamble, *phases = example.split("\n## ")
    assert len(phases) == 3, "Expected three Widgetron phases"
    authority, marker, outcomes = preamble.partition("defines ")
    assert marker, "Missing goal definitions"
    assert "The accepted Widgetron ToR" in authority, "Missing goal authority"
    definitions = outcomes.partition(".")[0]
    known = set(re.findall(r"`(G\d+)` \([^)]+\)", definitions))
    for phase in phases:
        intro = phase.partition("\n### ")[0]
        _field(intro, "Idea")
        _field(intro, "Validation")
        evidence = intro.partition("\nValidation:")[2].partition("\n\n")[0].strip()
        assert evidence.endswith("."), "Incomplete validation"
        assert len(evidence.split()) > 1, "Missing validation details"
        goals = _field(intro, "Goals").removesuffix(".")
        for goal in goals.split(","):
            assert goal.strip() in known, f"Undefined goal: {goal}"


def test_example_phase_goals(widgetron: str) -> None:
    """Check all three phases against the shipped definitions."""
    _check_phases(widgetron)


@pytest.mark.parametrize(
    ("field", "replacement", "error"),
    [
        ("Goals", "", "Missing or empty Goals"),
        ("Goals", "Goals: ", "Missing or empty Goals"),
        ("Goals", "Goals: G1, G99.", "Undefined goal"),
        ("Validation", "", "Missing or empty Validation"),
        ("Validation", "Validation: ", "Missing or empty Validation"),
        ("Validation", "Validation: Compare outputs\n", "Incomplete validation"),
        ("Idea", "Idea: ", "Missing or empty Idea"),
    ],
)
def test_invalid_phase(
    widgetron: str, field: str, replacement: str, error: str
) -> None:
    """Reject broken fields even with stray ID mentions in the preamble."""
    broken = re.sub(
        rf"^{field}:.*$", replacement, widgetron, count=1, flags=re.MULTILINE
    )
    with pytest.raises(AssertionError, match=error):
        _check_phases("Unrelated reference to `G99`.\n" + broken)


def _roadmap(goals: list[int], phases: list[list[int]]) -> str:
    """Render generated citations in the three-phase Widgetron format."""
    definitions = ", ".join(f"`G{goal}` (outcome)" for goal in goals)
    sections = [f"The accepted Widgetron ToR defines {definitions}."]
    for number, phase in enumerate(phases, start=1):
        ids = ", ".join(f"G{goal}" for goal in phase)
        sections.append(
            f"## Phase {number}\nIdea: Compare results.\nGoals: {ids}.\n"
            "Validation: Check outputs.\n"
        )
    return "\n".join(sections)


@st.composite
def _citations(draw: st.DrawFn) -> tuple[list[int], list[list[int]]]:
    """Draw definitions and three independent lists of known references."""
    goals = draw(st.lists(st.integers(1, 999), min_size=1, max_size=8, unique=True))
    phase = st.lists(st.sampled_from(goals), min_size=1, max_size=5)
    return goals, draw(st.lists(phase, min_size=3, max_size=3))


@given(case=_citations(), index=st.integers(0, 2))
def test_generated_references(
    case: tuple[list[int], list[list[int]]], index: int
) -> None:
    """One dangling reference invalidates an otherwise resolvable roadmap."""
    goals, phases = case
    _check_phases(_roadmap(goals, phases))
    phases[index] = [*phases[index], max(goals) + 1]
    with pytest.raises(AssertionError, match="Undefined goal"):
        _check_phases(_roadmap(goals, phases))


@given(
    case=_citations(),
    index=st.integers(0, 2),
    field=st.sampled_from(["Idea", "Goals", "Validation"]),
    blank=st.one_of(st.none(), st.text(alphabet=" \t", max_size=10)),
)
def test_generated_missing_fields(
    case: tuple[list[int], list[list[int]]], index: int, field: str, blank: str | None
) -> None:
    """Require the named field in each phase, even when other phases have it."""
    sections = _roadmap(*case).split("\n## ")
    replacement = "" if blank is None else f"{field}:{blank}"
    sections[index + 1] = re.sub(
        rf"^{field}:.*$", replacement, sections[index + 1], flags=re.MULTILINE
    )
    with pytest.raises(AssertionError, match=f"Missing or empty {field}"):
        _check_phases("\n## ".join(sections))


@given(
    rule=st.sampled_from([
        ("A ToR is mandatory before authoring.", "ToR prerequisite"),
        ("Wait for an accepted ToR before grooming.", "ToR prerequisite"),
        ("Inferred goals are accepted.", "Implicit approval"),
        ("An inferred goal is accepted.", "Implicit approval"),
    ]),
    space=st.text(alphabet=" \t\n", min_size=1, max_size=6),
    upper=st.booleans(),
    position=st.integers(0, 2),
)
def test_generated_contradictions(
    *, rule: tuple[str, str], space: str, upper: bool, position: int
) -> None:
    """Reject forbidden instructions regardless of case, wrapping or position."""
    sentence, error = rule
    prose = ["Read the brief.", "Preserve the source."]
    words = sentence.upper() if upper else sentence.lower()
    prose.insert(position, space.join(words.split()))
    with pytest.raises(AssertionError, match=error):
        _check_fallback(AUTHOR, " ".join(prose))
