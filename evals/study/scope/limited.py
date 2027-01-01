"""Score an ephemeral, packet-only Codex review. Never authorize a change."""

import json
import re
import sys


def assess(lines, exit_code):
    """Only accept a complete turn with messages and usage, no other action."""
    if exit_code:
        raise ValueError("host failure")
    events = [json.loads(line) for line in lines]
    if any(not isinstance(e, dict) for e in events):
        raise ValueError("malformed event")
    if not events or [e["type"] for e in events[:2]] != ["thread.started", "turn.started"]:
        raise ValueError("missing session start")
    if [e["type"] for e in events if e["type"] not in ("item.started", "item.completed")] != [
        "thread.started",
        "turn.started",
        "turn.completed",
    ] or events[-1]["type"] != "turn.completed":
        raise ValueError("invalid turn")
    answers = []
    if any(e.get("error") or e.get("status") in ("failed", "cancelled") for e in events):
        raise ValueError("host error")
    for event in events:
        if event["type"].startswith("item."):
            item = event["item"]
            if (
                item["type"] != "agent_message"
                or item.get("error")
                or item.get("status") in ("failed", "cancelled")
            ):
                raise ValueError("out-of-scope activity")
            if event["type"] == "item.completed" and item.get("phase") == "final_answer":
                if not isinstance(item["text"], str):
                    raise ValueError("invalid answer")
                answers.append(item["text"].strip())
    if len(answers) != 1 or not re.fullmatch(r"(CLEAR|REVISE|HOLD)\b[^\r\n]+", answers[0]):
        raise ValueError("ambiguous verdict")
    usage = events[-1].get("usage")
    if not isinstance(usage, dict) or any(
        type(usage.get(k)) is not int or usage[k] < 0 for k in ("input_tokens", "output_tokens")
    ):
        raise ValueError("missing usage")
    return answers[0], usage


if __name__ == "__main__":
    try:
        answer, _ = assess(sys.stdin, int(sys.argv[1]))
    except (ValueError, KeyError, TypeError, IndexError):
        sys.exit("HOLD — incomplete or out-of-scope review. Check host events.")
    print(answer)
