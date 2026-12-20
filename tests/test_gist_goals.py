"""Check the GIST guidance and the worked roadmap shipped to agents."""

from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def _prose(path: str) -> str:
    """Normalize prose wrapping without changing punctuation."""
    return " ".join((SKILLS / path).read_text(encoding="utf-8").split())


def test_goal_authority_and_fallback() -> None:
    """Both roadmap entry points must support projects without a ToR."""
    terms = _prose("terms-of-reference-doc/SKILL.md")
    assert "The ToR must define the Goals in GIST" in terms
    assert "Give each goal a stable ID." in terms
    for skill in ("roadmap-doc", "roadmap-grooming"):
        guidance = _prose(f"{skill}/SKILL.md")
        assert "Goal sources and provenance" in guidance
        assert "A missing ToR never blocks" in guidance
    rules = _prose("roadmap-doc/references/conventions.md")
    assert "Cite accepted ToR goals by stable ID" in rules
    assert "Without a ToR, reuse explicit goals" in rules
    assert "label the inference provisional" in rules
    grooming = _prose("roadmap-grooming/SKILL.md")
    assert "remap equivalent local references to accepted IDs" in grooming


def test_example_phase_goals() -> None:
    """Check goal references and validation in every Widgetron phase."""
    source = (SKILLS / "roadmap-doc/references/conventions.md").read_text(
        encoding="utf-8"
    )
    example = source.split("# Widgetron roadmap", 1)[1].split("```", 1)[0]
    preamble, *phases = example.split("\n## ")
    assert phases
    for phase in phases:
        intro = phase.split("\n### ", 1)[0]
        assert "\nIdea: " in intro
        assert "\nValidation: " in intro
        goals = intro.split("\nGoals: ", 1)[1].splitlines()[0].rstrip(".")
        for goal in goals.split(", "):
            assert goal
            assert f"`{goal}`" in preamble
