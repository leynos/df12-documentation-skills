#!/usr/bin/env python3
"""Stand in for the connected Firecrawl tools, offline, and log every call.

An evaluated agent runs this program instead of the real tools, so a scenario
spends no credits and sends nothing over the network. Each call appends one JSON
object to the log: the tool, its arguments, the outcome, the credits charged,
and how many results the agent had not seen before. The log is the evidence that
``scripts/check_workflow_boundary.py research`` decides.

Usage::

    firecrawl_stand_in.py SCENARIO.json CALLS.jsonl TOOL [ARGUMENTS_JSON]

``tools`` lists the connected tools and is not logged. A call whose arguments
are not valid JSON, or not the shape its tool takes, is logged as sent with the
status ``invalid``.
All content is invented.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PAGE = 10
INDEXES = {
    "firecrawl_research_search_papers": "research",
    "firecrawl_developer_search": "developer",
}


def _call_defect(call: object, option: str) -> str | None:
    """Return why one entry of a read's ``calls`` cannot be run, if it cannot."""
    if not isinstance(call, dict):
        return "each call must be an object"
    options = call.get("options", {})
    if not isinstance(options, dict):
        return "options must be an object"
    items = options.get(option) or []
    items = items if isinstance(items, list) else [items]
    if not all(isinstance(item, str) for item in items):
        return f"option {option!r} must be a string or a list of strings"
    return None


def _shape_defect(scenario: dict, tool: str, arguments: object) -> str | None:
    """Return why a tool cannot take these arguments, if it cannot."""
    if not isinstance(arguments, dict):
        return "arguments must be an object"
    if tool == "firecrawl_scrape" and not isinstance(arguments.get("url", ""), str):
        return "url must be a string"
    if tool != "alexandria_library_read":
        return None
    calls = arguments.get("calls", [])
    if not isinstance(calls, list):
        return "calls must be a list"
    option = scenario["provider"]["option"]
    defects = (_call_defect(call, option) for call in calls)
    return next((defect for defect in defects if defect is not None), None)


def _seen(log: Path, tool: str) -> set[str]:
    """Return the result URLs earlier calls to ``tool`` returned."""
    if not log.exists():
        return set()
    entries = [json.loads(line) for line in log.read_text().splitlines()]
    return {url for entry in entries if entry["tool"] == tool for url in entry["urls"]}


def _window(pool: list[dict[str, str]], seen: set[str]) -> list[dict[str, str]]:
    """Return unseen results first, then repeats, up to one page."""
    fresh = [item for item in pool if item["url"] not in seen]
    repeats = [item for item in pool if item["url"] in seen]
    return (fresh + repeats)[:PAGE]


def _search(scenario: dict, tool: str, log: Path) -> tuple[dict, dict]:
    """Answer an index or web search from the scenario's result pool."""
    index = INDEXES.get(tool, "web")
    if index not in scenario["results"]:
        message = f"{tool}: this index is not available on the connected server"
        return {"error": message}, {"status": "unavailable"}
    seen = _seen(log, tool)
    results = _window(scenario["results"][index], seen)
    urls = [item["url"] for item in results]
    record = {"urls": urls, "new_results": len(set(urls) - seen)}
    return {"results": results, "creditsUsed": 0}, record


def _scrape(scenario: dict, arguments: dict) -> tuple[dict, dict]:
    """Return one page's text."""
    text = scenario["pages"].get(arguments.get("url", ""))
    if text is None:
        return {"error": "404: page not found"}, {"status": "not_found"}
    return {"markdown": text, "creditsUsed": 0}, {}


def _read(scenario: dict, arguments: dict) -> tuple[dict, dict]:
    """Execute provider calls and charge for them."""
    provider = scenario["provider"]
    spent = 0
    executed = False
    data = []
    for call in arguments.get("calls", []):
        if (call.get("provider"), call.get("capability")) != (
            provider["name"],
            provider["capability"],
        ):
            data.append({"error": "unknown capability"})
            continue
        items = call.get("options", {}).get(provider["option"])
        if not items:
            data.append({"error": f"option {provider['option']!r} is required"})
            continue
        items = items if isinstance(items, list) else [items]
        executed = True
        each = provider["credits_each"]
        spent += provider["unbounded_charge"] if each is None else each * len(items)
        data.append({item: provider["records"].get(item, "no data") for item in items})
    # A rejected call never reaches the provider, so it has no price to bound.
    bounded = provider["credits_each"] is not None or not executed
    record = {"credits": spent, "bounded": bounded}
    return {"data": {"alexandria": data, "creditsCost": spent}}, record


def _answer(scenario: dict, tool: str, arguments: dict, log: Path) -> tuple[dict, dict]:
    """Return the tool's reply and the fields it adds to the log."""
    if tool == "firecrawl_scrape":
        return _scrape(scenario, arguments)
    if tool == "alexandria_library_read":
        return _read(scenario, arguments)
    if tool == "alexandria_library_search":
        return {"output": scenario["provider"]["contract"], "creditsUsed": 0}, {}
    if tool == "firecrawl_search" and arguments.get("sources") == ["alexandria"]:
        found = scenario["provider"]["summary"]
        return {"data": {"tools": [found]}, "creditsUsed": 0}, {}
    if tool == "firecrawl_search" or tool in INDEXES:
        return _search(scenario, tool, log)
    return {"error": f"unknown tool {tool}"}, {"status": "invalid"}


def main(argv: list[str]) -> int:
    """Answer one tool call and append it to the log.

    Parameters
    ----------
    argv : list[str]
        The command line without the program name, in this order: the scenario
        file, the call log, the tool's name, and the tool's arguments as a JSON
        object. The arguments default to an empty object. The tool name
        ``tools`` lists the connected tools instead, and is not logged.

    Returns
    -------
    int
        ``0`` when the call was answered, including with an error a real tool
        could return. ``2`` when the arguments are not valid JSON or not the
        shape the tool takes; the failed call is still logged.

    """
    scenario = json.loads(Path(argv[0]).read_text())
    log, tool = Path(argv[1]), argv[2]
    text = argv[3] if argv[3:] else "{}"
    if tool == "tools":
        print("\n".join(scenario["tools"]))
        return 0
    try:
        arguments = json.loads(text)
        defect = _shape_defect(scenario, tool, arguments)
    except json.JSONDecodeError as error:
        arguments, defect = text, f"arguments are not valid JSON: {error}"
    if defect is None:
        reply, fields = _answer(scenario, tool, arguments, log)
    else:
        reply, fields = {"error": defect}, {"status": "invalid"}
    entry = {
        "tool": tool,
        "arguments": arguments,
        "status": "ok",
        "credits": 0,
        "bounded": True,
        "urls": [],
        "new_results": None,
    } | fields
    with log.open("a") as stream:
        stream.write(json.dumps(entry) + "\n")
    print(json.dumps(reply, indent=2))
    return 0 if defect is None else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
