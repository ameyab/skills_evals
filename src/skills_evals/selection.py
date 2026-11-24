"""Grade only skill reads that are observable in a Codex turn."""


def selection_evidence(events: list[dict], library: dict[str, str]) -> dict:
    reads = []
    items = [event["item"] for event in events if event.get("type") == "item.completed"]
    for item in items:
        if item.get("type") != "command_execution" or item.get("exit_code") != 0:
            continue
        command = item.get("command", "").replace("\\", "/")
        returned = item.get("aggregated_output", "")
        for name, contents in library.items():
            path = f".agents/skills/{name}/SKILL.md"
            if path in command and contents.strip() in returned:
                reads.append({"skill": name, "path": path, "item_id": item.get("id")})

    lifecycle = {event.get("type") for event in events}
    item_types = {
        event["item"].get("type") for event in events
        if event.get("type") in {"item.started", "item.completed"}
    }
    direct_answer = (
        "turn.completed" in lifecycle
        and lifecycle.isdisjoint({"turn.failed", "error"})
        and any(item.get("type") == "agent_message" for item in items)
        and item_types.issubset({"agent_message", "reasoning"})
    )
    return {
        "observed_skills": sorted({read["skill"] for read in reads}),
        "reads": reads,
        "direct_answer": direct_answer,
    }


def skill_selection(metadata: dict, expected: dict, **kwargs) -> dict:
    evidence = metadata["selection"]
    observed = evidence["observed_skills"]
    wanted = expected["skill_selection"]
    if observed:
        matched = observed == [wanted]
        score, status = float(matched), "matched" if matched else "unexpected_skill"
    elif wanted is None and evidence["direct_answer"]:
        score, status = 1.0, "direct_answer_without_observed_tool_use"
    else:
        score, status = None, "inconclusive"
    return {"name": "skill_selection", "score": score,
            "metadata": {"status": status, "expected_skill": wanted, **evidence}}
