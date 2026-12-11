#!/usr/bin/env python3
"""Quick Triage Macros: multi-step Suzaku curation views.

Suzaku pipes {"plugin_id", "action_id", "state"} on stdin and applies the returned
AppAction list in order. Each macro starts from a clean slate (All Items, no filters)
so it never stacks on whatever filters were active before.
"""
import json
import sys

RESET = [{"type": "navigate", "target": "all"}, {"type": "clear_filters"}]

MACROS = {
    "untriaged-queue": {
        "toast": "Untriaged queue",
        "steps": RESET + [
            {"type": "set_sort", "key": "rating", "dir": "asc"},
            {"type": "set_filter", "unseen_only": True},
        ],
    },
    "top-favorites": {
        "toast": "4★+ favorites",
        "steps": RESET + [
            {"type": "set_sort", "key": "rating", "dir": "desc"},
            {"type": "set_filter", "min_rating": 4, "favourite_only": True},
        ],
    },
    "large-videos": {
        "toast": "Videos, largest first",
        "steps": RESET + [
            {"type": "set_sort", "key": "size", "dir": "desc"},
            {"type": "set_filter", "kinds": ["video"]},
        ],
    },
    "portrait-reference-pack": {
        "toast": "Portrait reference pack",
        "steps": RESET + [
            {"type": "set_sort", "key": "rating", "dir": "desc"},
            {"type": "set_filter", "kinds": ["image"], "orientation": "portrait", "min_rating": 3},
        ],
    },
    "unsorted-inbox": {
        "toast": "Unsorted inbox",
        "steps": [
            {"type": "navigate", "target": "unsorted"},
            {"type": "set_sort", "key": "created", "dir": "desc"},
        ],
    },
}


def read_payload():
    """Read the Suzaku hook payload from stdin; tolerate empty or malformed input."""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        payload = {}
    return payload if isinstance(payload, dict) else {}


def main():
    payload = read_payload()
    action_id = str(payload.get("action_id") or "")
    macro = MACROS.get(action_id)
    if macro is None:
        known = ", ".join(sorted(MACROS))
        out = {"toast": f"Unknown macro `{action_id}` (known: {known})", "actions": []}
    else:
        # Suzaku applies the actions in order and shows the last action's result as the toast,
        # so every macro ends with the step whose message is most useful (usually set_filter).
        out = {"toast": macro["toast"], "actions": macro["steps"]}
    json.dump(out, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
