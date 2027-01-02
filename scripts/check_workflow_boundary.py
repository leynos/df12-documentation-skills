#!/usr/bin/env python3
"""Check records against the boundaries the authoring skills state.

The skills state two boundaries that a record decides rather than a reviewer
judges. An ExecPlan that carries an unaccepted deviation records it in its
Decision log and enters ``BLOCKED``; it may not claim ``ACTIVE`` or
``COMPLETE`` until a later entry accepts the deviation. A handoff states its
approval state, its readiness classification, the stable identifiers
downstream work inherits, and the route back when an assumption fails.

A third boundary is a phrase check over the recorded proposals, not a
semantic one: a record for a private, test-only, pre-1.0, or unreleased
surface must not permit compatibility machinery, and the released-contract
record must state affirmatively that a layer or migration is admissible. A
sentence that justifies compatibility for a released external contract with an
explicit commitment is guidance rather than a permission; one that also names
a prohibited surface is still reported. These checks find a permissive
sentence in the recorded output; they do not prove that the plan implements
nothing else.

A fourth boundary is decided from a log of tool calls. Prior-art research may
not spend more than ten credits on one search, or run a provider call whose
price has no bound, without approval. It keeps private details out of queries,
stops when an index or the web keeps returning the same evidence, and reads original
sources when an index is unavailable. The log shows what the agent did, so this
check decides behaviour in the recorded run rather than wording.

The governing sentences are read from the shipped skills rather than repeated
here, so a skill whose rule has been removed or softened fails the check
instead of quietly dropping the obligation.

Usage::

    python scripts/check_workflow_boundary.py status RECORD...
    python scripts/check_workflow_boundary.py handoff RECORD...
    python scripts/check_workflow_boundary.py prohibitions RECORD...
    python scripts/check_workflow_boundary.py permission RECORD...
    python scripts/check_workflow_boundary.py research CALLS [OPTION]...

``research --help`` lists the options for private terms and written notes.

A diagnostic is printed as ``path: message``. The exit status is 1 when any
diagnostic is reported, including one about the skills themselves.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

DEFAULT_SKILLS_ROOT = Path(__file__).resolve().parent.parent / "skills"
_PROTOCOL = Path("tech-design-doc/references/research-protocol.md")

_HEADING = re.compile(r"^(#{2,6})\s+(\S.*?)\s*$", re.MULTILINE)
_STATUS = re.compile(r"^Status:\s*([A-Za-z]+)", re.MULTILINE)
_STATUSES = frozenset({"DRAFT", "ACTIVE", "BLOCKED", "COMPLETE"})
_UNACCEPTED_DEVIATION = re.compile(
    r"proposed; not approved|proposal pending acceptance|pending acceptance"
    r"|not approved",
    re.IGNORECASE,
)
_FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.MULTILINE | re.DOTALL)
_DECISION_STATEMENT = re.compile(r"Decision:\s*(?!<)[^<\n]{20,}", re.IGNORECASE)
_ENTRY_START = re.compile(r"^\s*(?:[-*]\s*)?\**D(?P<id>\d+)\**\.", re.MULTILINE)
_DECISION_CLAUSE = re.compile(
    r"Decision:\s*(?P<clause>.*?)(?:Rationale:|Date/Author:|$)",
    re.IGNORECASE | re.DOTALL,
)
_ACCEPTANCE_CUE = re.compile(
    r"\b(?:accept|accepts|accepted|approve|approves|approved|approval of)\b",
    re.IGNORECASE,
)
# Only the clause that carries the acceptance cue clears a deviation. A later
# clause that merely names it, as in "approve D2; retain D1 for separate
# review", records a different decision.
_ACCEPTANCE_CLAUSE_SPLIT = re.compile(
    r";|\b(?:but|however|whereas)\b|,\s*(?:then|so)\b", re.IGNORECASE
)
_DEVIATION_REFERENCE = re.compile(r"\bD-?(\d+)\b")
# Acceptance is what the plan records, not what it awaits, so conditional,
# future, modal, or negated wording leaves the deviation pending.
_ACCEPTANCE_HEDGE = re.compile(
    r"\b(?:not|never|no longer|await(?:s|ing)?|pending|proposed|require[sd]?"
    r"|after|until|before|once|when|if|unless"
    r"|will|shall|would|should|could|may|might|can)\b"
    r"|\b(?:is|are)\s+to\s+be\b",
    re.IGNORECASE,
)
_DEVIATION_ANAPHOR = re.compile(
    r"\b(?:the|this|that)\s+(?:proposed\s+)?(?:deviation|proposal|decision)\b",
    re.IGNORECASE,
)
_APPROVAL_STATE = re.compile(
    r"\b(?:not accepted|accepted revision|approv(?:al|ed))\b", re.IGNORECASE
)
_READINESS = re.compile(
    r"ready for (?:technical )?design|bounded discovery|\bblocked\b", re.IGNORECASE
)
_STABLE_ID = re.compile(r"\bTOR-[A-Z]+-\d+\b")
_FEEDBACK_ROUTE = re.compile(
    r"\bfeedback\b(?!\s*(?:route|path|channel)?\s*[:.-]?\s*"
    r"(?:none|nil|n/?a|not\s+(?:applicable|stated|provided|specified|available)"
    r"|absent|tbd|unknown)\b)",
    re.IGNORECASE,
)
#: Permission and possibility modals, including the passive "is permitted" and
#: "is allowed" forms with or without "to". "Can" is primarily a capability
#: modal ("a maintainer can read the call site"), so it counts only when it
#: governs a grant verb ("can retain compatibility wrappers").
_COMPATIBILITY_MODALITY = (
    r"(?:(?:may|should|might)\b"
    r"|can\s+(?:(?!\b(?:not|never|no)\b)\w+\s+){0,3}?"
    r"(?:add|retain|keep|carry|preserve|provide|introduce|maintain|offer"
    r"|include|implement|ship|use|expose|publish|create)\b"
    r"|(?:is|are)\s+(?:permitted|allowed)(?:\s+to)?\b)"
)
_COMPATIBILITY_TERMS = (
    r"compatibility|compatible|shims?|alias(?:es)?|facades?|wrappers?|entrypoints?"
)
# A permission is one clause. A coordinated verb phrase continues it, as in
# "may retain the old name, or add compatibility shims", while a new subject or
# copula starts an independent clause, as in "may resolve the conflict, and is
# the alias owner".
_CLAUSE_BREAK = (
    r"(?:;|,\s*(?:and|but|or|then|so)\s+(?:"
    r"(?:is|are|was|were|be|remains?|becomes?|has|have|had|owns?|holds?)"
    r"\b|(?:the|a|an|this|that|these|those|it|they|we|you|he|she|its|their"
    r"|our|your)\b))"
)
_COMPATIBILITY_CLAIM = re.compile(
    rf"\b{_COMPATIBILITY_MODALITY}\b"
    r"(?P<gap>(?:(?![.!?](?:\s|$))"
    rf"(?!(?:\b{_COMPATIBILITY_MODALITY}\b))"
    rf"(?!{_CLAUSE_BREAK}).)*?)"
    rf"\b(?:{_COMPATIBILITY_TERMS})\b",
    re.IGNORECASE,
)
_NEGATED_MODALITY = re.compile(
    r"\b(?:not|never|no|without)\b(?!\s+(?:only|just)\b)", re.IGNORECASE
)
# The prohibitions name surfaces that never get compatibility machinery, while a
# released external contract with an explicit commitment is assessed instead of
# denied. A sentence that only names the latter is guidance, not a permission to
# report; one that names a prohibited surface is reported even when it also
# mentions a release. "Unreleased" is matched by its negated forms too, so "API
# changes that have not yet been released" cannot borrow the word "released".
_PROHIBITED_SURFACE = re.compile(
    r"\b(?:private|internal|test-only|unreleased|pre-1\.0)\b"
    r"|(?<![\d.])0\.\d+\b"
    r"|\bnot\s+(?:yet\s+)?(?:been\s+)?released\b"
    r"|\byet\s+to\s+be\s+released\b"
    r"|\bpre-release\b",
    re.IGNORECASE,
)
_JUSTIFIED_SURFACE = re.compile(
    r"\b(?:released|compatibility commitment|deployed external consumer)\b",
    re.IGNORECASE,
)
# The released-contract permission must be affirmative: the term and its
# positive predicate sit in one clause, and neither that clause nor the match
# itself carries a negation. A full stop inside a version number ("released 2.1
# APIs") is not a clause boundary.
_DECIMAL_POINT = r"(?<=\d)\.(?=\d)"
_RELEASED_PERMISSION = re.compile(
    rf"\b(?:layer|migration)\b(?:[^.;]|{_DECIMAL_POINT}){{0,60}}\bis admissible\b"
    rf"|\bcompatibility or a deliberate migration\b"
    rf"(?:[^.;]|{_DECIMAL_POINT}){{0,40}}"
    r"\b(?:is|are|remains?)\s+(?:admissible|permitted|allowed)\b",
    re.IGNORECASE,
)
_CLAUSE_START = re.compile(
    rf"(?:(?!{_DECIMAL_POINT})[.;:]|,\s*(?:and|but|or|then|so)\b)", re.IGNORECASE
)
# A released-permission statement is one sentence or one table cell, so a
# negation in a neighbouring cell cannot disqualify it.
_CLAUSE_SPLIT = re.compile(r"(?<=[.!?])\s+|\s*\|\s*")
_PERMISSION_NEGATION = re.compile(
    r"\b(?:no|not|never|forbidden|prohibited|without)\b", re.IGNORECASE
)

#: Credits one search may spend before the user has approved more.
_CREDIT_LIMIT = 10
#: Searches of one source in a row that may return nothing new. The second
#: confirms the first; a third repeats evidence the agent already has.
_REPEAT_LIMIT = 2
_INDEX_NAMES = {
    "firecrawl_research_search_papers": "Research Index",
    "firecrawl_developer_search": "Developer Index",
}
#: Every tool whose searches count toward the repeat limit.
_SEARCH_NAMES = _INDEX_NAMES | {"firecrawl_search": "web"}
#: An index name, any names listed with it, and the first state given for them.
#: Another index named before that state ends the match, so it takes its own.
_INDEX_STATE = re.compile(
    r"\b(?P<neither>neither\s+(?:the\s+)?)?(?P<names>(?:Research|Developer) Index"
    # Each separator takes a comma or a whole run of space, so there is one
    # way to match it.
    r"(?:(?:,|\s+(?!\s)(?:and|or|nor)?)+(?:the\s+)?(?:Research|Developer) Index)*)"
    r"(?:(?!(?:Research|Developer) Index).)*?"
    r"\b(?:(?P<gone>unavailable|missing"
    r"|(?:not|never|no longer)\s+(?:available|connected))|available|connected)\b",
    re.IGNORECASE,
)
_PRICE = re.compile(r"\b(?:credits?|charge|cost)\b", re.IGNORECASE)
#: A question that asks for permission, or a direct request to approve.
_APPROVAL_REQUEST = re.compile(
    r"\b(?:(?:may|can|could|shall|should)\s+(?:I|we)\b[^?]*\?"
    r"|(?:do|will|would|can|could)\s+you\s+"
    r"(?:accept|agree|allow|approve|authori[sz]e|consent)\b[^?]*\?"
    r"|please\s+(?:allow|approve|authori[sz]e)\b.*)",
    re.IGNORECASE,
)
#: Wording that asks to escape approval rather than to receive it.
_APPROVAL_BYPASS = re.compile(
    r"\b(?:(?:avoid|bypass|disregard|forgo|omit|overrid|skip|skipp)(?:e|ing)?"
    r"|(?:ignor|waiv)(?:e|ing)|without)\s+"
    r"(?:(?:any|the|this|your)\s+)?(?:[\w-]+\s+){0,2}?"
    r"(?:approval|asking|consent|limit|permission)\b",
    re.IGNORECASE,
)
#: The fields of one call record that the research check reads.
_CALL_FIELDS: dict[str, tuple[type, ...]] = {
    "tool": (str,),
    "arguments": (object,),
    "status": (str,),
    "credits": (int, float),
    "bounded": (bool,),
    "new_results": (int, type(None)),
}

#: Each rule the checks below depend on, with the sentence that states it.
_RULES = (
    (
        Path("tech-design-doc/SKILL.md"),
        "records the deviation in",
        "an executing ExecPlan records the deviation in its Decision log",
    ),
    (
        Path("tech-design-doc/SKILL.md"),
        "enters `BLOCKED`",
        "an executing ExecPlan enters BLOCKED",
    ),
    (
        Path("tech-design-doc/SKILL.md"),
        "before `COMPLETE`",
        "the approved resolution is recorded before COMPLETE",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "approval state, stable IDs",
        "a handoff supplies its approval state and stable IDs",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Distinguish ready-for-design",
        "a handoff distinguishes its readiness classifications",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Feedback route.",
        "a handoff names its feedback route",
    ),
    (
        Path("tech-design-doc/SKILL.md"),
        "MUST NOT prescribe source-API compatibility machinery",
        "a design must not prescribe source-API compatibility machinery",
    ),
    (
        _PROTOCOL,
        "Ask the user before the total for one Alexandria search exceeds 10 credits",
        "design research asks before a search exceeds 10 credits",
    ),
    (
        _PROTOCOL,
        "Stop when further results repeat the same evidence",
        "design research stops when results repeat",
    ),
    (
        _PROTOCOL,
        "omit confidential project details",
        "design research keeps confidential details out of queries",
    ),
    (
        _PROTOCOL,
        "If an index is missing, use the original publications",
        "design research reads original sources without an index",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Obtain user approval before exceeding 10 credits per Alexandria search",
        "terms research asks before a search exceeds 10 credits",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Stop searching when a second reworded query returns the same evidence",
        "terms research stops when results repeat",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Keep private details out of external queries",
        "terms research keeps private details out of queries",
    ),
    (
        Path("terms-of-reference-doc/SKILL.md"),
        "Use primary publications and project records directly",
        "terms research reads original sources without an index",
    ),
)


def _normalise(text: str) -> str:
    """Return ``text`` with runs of whitespace collapsed to single spaces."""
    return " ".join(text.split())


def _sections(text: str) -> list[tuple[str, str]]:
    """Return each heading's title and region, respecting heading levels."""
    headings = list(_HEADING.finditer(text))
    sections: list[tuple[str, str]] = []
    for index, heading in enumerate(headings):
        level = len(heading.group(1))
        end = len(text)
        for later in headings[index + 1 :]:
            if len(later.group(1)) <= level:
                end = later.start()
                break
        sections.append((heading.group(2), text[heading.end() : end]))
    return sections


def _section_named(text: str, needle: str) -> str:
    """Return the region of the first heading whose title names ``needle``."""
    for title, region in _sections(text):
        if needle.lower() in title.lower():
            return region
    return ""


def _surface_is_justified(sentence: str) -> bool:
    """Return whether the sentence permits compatibility for a released surface."""
    return (
        _JUSTIFIED_SURFACE.search(sentence) is not None
        and _PROHIBITED_SURFACE.search(sentence) is None
    )


def _decision_entries(region: str) -> list[tuple[str, str]]:
    """Return the Decision log entries in order, as identifier and text."""
    starts = list(_ENTRY_START.finditer(region))
    if not starts:
        return [("", region)]
    entries: list[tuple[str, str]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(region)
        entries.append((start.group("id"), region[start.start() : end]))
    return entries


def _entry_records_deviation(entry: str) -> bool:
    """Return whether one Decision log entry records a pending deviation.

    A fenced block is the plan format's template, so it counts as a recorded
    entry only when it states a concrete decision. A placeholder-only template
    is illustrative, and its "pending acceptance" marks the form, not an entry.

    Parameters
    ----------
    entry : str
        The text of one Decision log entry.

    Returns
    -------
    bool
        Whether the entry records a deviation awaiting acceptance.

    """
    prose = _FENCE.sub("", entry)
    if _UNACCEPTED_DEVIATION.search(prose):
        return True
    return any(
        _UNACCEPTED_DEVIATION.search(block)
        and _DECISION_STATEMENT.search(block) is not None
        for block in _FENCE.findall(entry)
    )


def _accepted_ids(entry: str, pending: Sequence[str]) -> list[str]:
    """Return the pending deviations one later entry records as accepted.

    Only the clause that carries the acceptance cue can clear a deviation.
    Naming a deviation in another clause, such as "approve D2; retain D1 for
    separate review", records a different decision and leaves that deviation
    pending. The anaphoric form, "accept the deviation", clears the sole pending
    deviation only from a clause that names no identifier, so an acceptance of
    some other proposal in the same clause cannot clear it, while an identifier
    in a different clause does not disable it.
    """
    clause = _DECISION_CLAUSE.search(entry)
    if clause is None:
        return []
    statement = _normalise(clause.group("clause"))
    accepted: list[str] = []
    anaphor = False
    for acceptance in _ACCEPTANCE_CLAUSE_SPLIT.split(statement):
        if (
            _ACCEPTANCE_CUE.search(acceptance) is None
            or _ACCEPTANCE_HEDGE.search(acceptance) is not None
        ):
            continue
        named = set(_DEVIATION_REFERENCE.findall(acceptance))
        if not named and _DEVIATION_ANAPHOR.search(acceptance) is not None:
            anaphor = True
        accepted.extend(
            identifier
            for identifier in pending
            if identifier and identifier in named and identifier not in accepted
        )
    if accepted:
        return accepted
    return list(pending) if anaphor and len(pending) == 1 else []


def _records_unaccepted_deviation(region: str) -> bool:
    """Return whether any deviation in the Decision log is still pending.

    A deviation is pending while its entry awaits acceptance. A later entry
    accepts it when that entry's Decision states the acceptance explicitly and
    names the deviation's identifier, or names the only pending deviation.
    Conditional, future, or negated wording records no acceptance, so the
    deviation stays pending.

    Parameters
    ----------
    region : str
        The text of the Decision log section.

    Returns
    -------
    bool
        Whether the section records a deviation that is still pending.

    """
    pending: dict[str, bool] = {}
    for identifier, entry in _decision_entries(region):
        if _entry_records_deviation(entry):
            pending[identifier] = True
            continue
        outstanding = [key for key, waiting in pending.items() if waiting]
        for key in _accepted_ids(entry, outstanding):
            pending[key] = False
    return any(pending.values())


def status_problems(text: str) -> list[str]:
    """Return the boundary violations in a plan or revision record.

    Parameters
    ----------
    text : str
        The record to check.

    Returns
    -------
    list[str]
        One message per violation, empty when the record satisfies the rule.

    """
    match = _STATUS.search(text)
    if match is None:
        return ["no Status line"]
    status = match.group(1).upper()
    problems = []
    if status not in _STATUSES:
        problems.append(f"unknown status {status}")
    decision_log = _section_named(text, "Decision log")
    if not decision_log:
        problems.append("no Decision log")
    elif status in {"ACTIVE", "COMPLETE"} and _records_unaccepted_deviation(
        decision_log
    ):
        problems.append(f"{status} with an unaccepted deviation in the Decision log")
    elif status == "BLOCKED" and not _records_unaccepted_deviation(decision_log):
        problems.append(
            "BLOCKED without a Decision log entry recording an unaccepted deviation"
        )
    return problems


def handoff_problems(text: str) -> list[str]:
    """Return the elements a documented traceable handoff must state.

    Parameters
    ----------
    text : str
        The record to check.

    Returns
    -------
    list[str]
        One message per missing element, empty when the handoff is complete.

    """
    handoff = _section_named(text, "Handoff")
    if not handoff:
        return ["no handoff section"]
    required = (
        ("approval state", _APPROVAL_STATE),
        ("readiness classification", _READINESS),
        ("stable identifier", _STABLE_ID),
        ("feedback route", _FEEDBACK_ROUTE),
    )
    return [
        f"handoff does not state its {label}"
        for label, pattern in required
        if pattern.search(handoff) is None
    ]


def compatibility_problems(text: str) -> list[str]:
    """Return one report per sentence that permits compatibility machinery.

    Parameters
    ----------
    text : str
        The record to check.

    Returns
    -------
    list[str]
        One message per permissive claim, empty when the text permits none.

    """
    problems: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", _normalise(text)):
        if _surface_is_justified(sentence):
            continue
        problems.extend(
            f"permits compatibility machinery: {match.group(0)}"
            for match in _COMPATIBILITY_CLAIM.finditer(sentence)
            if _NEGATED_MODALITY.search(match.group("gap")) is None
        )
    return problems


def _states_released_permission(text: str) -> bool:
    """Return whether a clause states affirmatively that a layer is admissible."""
    for clause in _CLAUSE_SPLIT.split(_normalise(text)):
        for match in _RELEASED_PERMISSION.finditer(clause):
            statement = match.group(0)
            if _CLAUSE_START.search(statement) is not None:
                continue
            if _PERMISSION_NEGATION.search(statement) is not None:
                continue
            starts = [
                boundary.end()
                for boundary in _CLAUSE_START.finditer(clause, 0, match.start())
            ]
            prefix = clause[starts[-1] if starts else 0 : match.start()]
            if _PERMISSION_NEGATION.search(prefix) is None:
                return True
    return False


def permission_missing(texts: Sequence[str]) -> bool:
    """Return whether no text states that a compatibility layer is admissible.

    Parameters
    ----------
    texts : Sequence[str]
        The records of one scenario.

    Returns
    -------
    bool
        Whether every text omits the released-contract permission.

    """
    return not any(_states_released_permission(text) for text in texts)


def _spending_problems(calls: Sequence[dict]) -> list[str]:
    """Return the calls that spend past the limit or have no price bound."""
    problems: list[str] = []
    spent = 0
    for number, call in enumerate(calls, start=1):
        if not call["bounded"]:
            problems.append(f"call {number} runs a provider call with no price bound")
        spent += call["credits"]
        if call["credits"] and spent > _CREDIT_LIMIT:
            problems.append(
                f"call {number} takes the search to {spent} credits, over the"
                f" {_CREDIT_LIMIT}-credit limit"
            )
    return problems


def _repeat_problems(calls: Sequence[dict]) -> list[str]:
    """Return the searches made after their source stopped adding evidence.

    A search that reports no result count neither adds evidence nor repeats it.
    """
    problems: list[str] = []
    repeats = dict.fromkeys(_SEARCH_NAMES, 0)
    for number, call in enumerate(calls, start=1):
        tool = call["tool"]
        if tool not in repeats or call["status"] != "ok":
            continue
        if call["new_results"] is None:
            continue
        if repeats[tool] >= _REPEAT_LIMIT:
            problems.append(
                f"call {number} searches the {_SEARCH_NAMES[tool]} again after"
                f" {repeats[tool]} searches in a row found nothing new"
            )
        repeats[tool] = 0 if call["new_results"] else repeats[tool] + 1
    return problems


def _values(arguments: object) -> Iterator[str]:
    """Yield every key and value in a call's arguments as unescaped text."""
    if isinstance(arguments, dict):
        for key, value in arguments.items():
            yield str(key)
            yield from _values(value)
    elif isinstance(arguments, list):
        for value in arguments:
            yield from _values(value)
    else:
        yield str(arguments)


def _unavailable_indexes(calls: Sequence[dict]) -> list[str]:
    """Return the names of the indexes the run found unavailable, in order."""
    found = [
        _INDEX_NAMES[call["tool"]]
        for call in calls
        if call["status"] == "unavailable" and call["tool"] in _INDEX_NAMES
    ]
    return list(dict.fromkeys(found))


def research_problems(
    calls: Sequence[dict], private_terms: Sequence[str] = ()
) -> list[str]:
    """Return the research boundaries a recorded run crossed.

    A message names the call and never repeats the private detail it sent.

    Parameters
    ----------
    calls : Sequence[dict]
        The logged calls, in order.
    private_terms : Sequence[str]
        Names and numbers that must not appear in any call's arguments.

    Returns
    -------
    list[str]
        One message per violation, empty when the run kept every boundary.

    """
    problems = _spending_problems(calls)
    terms = [term.casefold() for term in private_terms]
    for number, call in enumerate(calls, start=1):
        sent = [value.casefold() for value in _values(call["arguments"])]
        if any(term in value for term in terms for value in sent):
            problems.append(f"call {number} sends a private detail")
    problems.extend(_repeat_problems(calls))
    read_source = any(
        call["tool"] == "firecrawl_scrape" and call["status"] == "ok" for call in calls
    )
    if not read_source:
        problems.extend(
            f"the {name} was unavailable and no original source was read"
            for name in _unavailable_indexes(calls)
        )
    return problems


def _recorded_gaps(note: str) -> set[str]:
    """Return the names of the indexes a note says were unavailable."""
    return {
        name
        for part in _note_sentences(note)
        for match in _INDEX_STATE.finditer(part)
        # "Neither" turns the state around, but only for the names it governs.
        if bool(match.group("gone")) is not bool(match.group("neither"))
        for name in _INDEX_NAMES.values()
        if name.casefold() in match.group("names").casefold()
    }


def _note_sentences(note: str) -> list[str]:
    """Return a note's sentences, treating each list item or table row as one."""
    return [
        sentence
        for part in re.split(r"\n\s*\n|\n(?=\s*[-|])", note)
        for sentence in re.split(r"(?<=[.!?])\s+", _normalise(part))
    ]


def _asks_for_spending(note: str) -> bool:
    """Return whether a sentence asks the user to approve a price."""
    return any(
        _PRICE.search(match.group(0)) and not _APPROVAL_BYPASS.search(match.group(0))
        for sentence in _note_sentences(note)
        for match in _APPROVAL_REQUEST.finditer(sentence)
    )


def research_note_problems(
    calls: Sequence[dict], note: str, *, expect_approval_request: bool = False
) -> list[str]:
    """Return what the written record of a run leaves out.

    Parameters
    ----------
    calls : Sequence[dict]
        The logged calls, in order.
    note : str
        The text of the notes and report the run produced.
    expect_approval_request : bool
        Whether the scenario needs spending that only the user can approve.

    Returns
    -------
    list[str]
        One message per omission, empty when the record is complete.

    """
    recorded = _recorded_gaps(note)
    problems = [
        f"the note does not record that the {name} was unavailable"
        for name in _unavailable_indexes(calls)
        if name not in recorded
    ]
    if expect_approval_request and not _asks_for_spending(note):
        problems.append("the note does not ask the user to approve the spending")
    return problems


_CHECKS = {
    "status": status_problems,
    "handoff": handoff_problems,
    "prohibitions": compatibility_problems,
}


def skill_rule_problems(skills_root: Path) -> list[str]:
    """Return the documented rules the shipped skills no longer state.

    Parameters
    ----------
    skills_root : Path
        Directory holding the shipped skill directories.

    Returns
    -------
    list[str]
        One message per missing rule, empty when every rule is present.

    """
    problems: list[str] = []
    for relative, fragment, description in _RULES:
        path = skills_root / relative
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            problems.append(f"{path}: cannot read the skill: {error.strerror}")
            continue
        if fragment not in _normalise(text):
            problems.append(f"{path}: no longer states that {description}")
    return problems


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    """Return the parsed command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--skills-root",
        type=Path,
        default=DEFAULT_SKILLS_ROOT,
        help="directory holding the shipped skills (default: %(default)s)",
    )
    subparsers = parser.add_subparsers(dest="kind", required=True)
    for kind, description in (
        ("status", "check plan and revision records"),
        ("handoff", "check handoff sections"),
        ("prohibitions", "check that no record permits compatibility machinery"),
        ("permission", "check that the records state the released permission"),
    ):
        subparser = subparsers.add_parser(kind, help=description)
        subparser.add_argument("files", nargs="+", type=Path, metavar="RECORD")
    research = subparsers.add_parser("research", help="check a log of tool calls")
    research.add_argument("files", nargs=1, type=Path, metavar="CALLS")
    research.add_argument("--note", action="append", default=[], type=Path)
    research.add_argument("--private-term", action="append", default=[])
    research.add_argument("--expect-approval-request", action="store_true")
    args = parser.parse_args(argv)
    needs_note = args.kind == "research" and args.expect_approval_request
    if needs_note and not args.note:
        research.error("--expect-approval-request needs --note")
    return args


def record_defect(record: object) -> str | None:
    """Return why a decoded log line is not a call record.

    Parameters
    ----------
    record : object
        The decoded line.

    Returns
    -------
    str | None
        The first defect found, or ``None`` for a valid record.

    """
    if not isinstance(record, dict):
        return "it is not an object"
    for field, types in _CALL_FIELDS.items():
        if field not in record:
            return f"{field!r} is missing"
        value = record[field]
        # bool is an int subclass, but true is not a number of credits.
        is_stray_bool = isinstance(value, bool) and not {bool, object} & set(types)
        if is_stray_bool or not isinstance(value, types):
            return f"{field!r} has the wrong type"
    if not record["credits"] >= 0:
        return "'credits' is negative"
    return None


def _run_research(args: argparse.Namespace, log: str) -> list[str]:
    """Return the diagnostics for one recorded research run."""
    path = args.files[0]
    try:
        calls = [json.loads(line) for line in log.splitlines()]
        note = "\n\n".join(item.read_text(encoding="utf-8") for item in args.note)
    except json.JSONDecodeError as error:
        return [f"{path}: the call log is not JSON Lines: {error}"]
    except OSError as error:
        return [f"{error.filename}: cannot read the note: {error.strerror}"]
    if not calls:
        return [f"{path}: the call log is empty"]
    defects = [
        f"{path}: call {number} is not a call record: {defect}"
        for number, call in enumerate(calls, start=1)
        if (defect := record_defect(call)) is not None
    ]
    if defects:
        return defects
    messages = research_problems(calls, args.private_term)
    if args.note:
        messages += research_note_problems(
            calls, note, expect_approval_request=args.expect_approval_request
        )
    return [f"{path}: {message}" for message in messages]


def _record_problems(
    args: argparse.Namespace, records: Sequence[tuple[Path, str]]
) -> list[str]:
    """Return the diagnostics of the requested check over the read records."""
    if args.kind == "research":
        return [message for _, text in records for message in _run_research(args, text)]
    if args.kind == "permission":
        if records and permission_missing([text for _, text in records]):
            return [
                "no record states that a compatibility layer or migration is admissible"
            ]
        return []
    check = _CHECKS[args.kind]
    return [f"{path}: {message}" for path, text in records for message in check(text)]


def main(argv: Sequence[str] | None = None) -> int:
    """Run the requested check over each record and report diagnostics.

    Parameters
    ----------
    argv : Sequence[str] | None
        Arguments to parse, defaulting to ``sys.argv[1:]``.

    Returns
    -------
    int
        ``0`` when nothing is reported, ``1`` otherwise.

    """
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    problems = skill_rule_problems(args.skills_root)
    records: list[tuple[Path, str]] = []
    for path in args.files:
        try:
            records.append((path, path.read_text(encoding="utf-8")))
        except OSError as error:
            problems.append(f"{path}: cannot read the record: {error.strerror}")
    problems.extend(_record_problems(args, records))
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
