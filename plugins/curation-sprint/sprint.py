#!/usr/bin/env python3
"""Curation Sprint: one-click review queues plus a full workspace reset for Suzaku.

Reads {"plugin_id", "action_id", "state"} on stdin, writes {"toast", "actions"} on stdout.
"""
import json
import sys

RESET = [{"type": "navigate", "target": "all"}, {"type": "clear_filters"}]

MACROS = {
    "unseen-videos": {
        "toast": "Unseen videos",
        "steps": RESET + [
            {"type": "set_sort", "key": "created", "dir": "desc"},
            {"type": "set_filter", "kinds": ["video"], "unseen_only": True},
        ],
    },
    "unseen-images": {
        "toast": "Unseen images",
        "steps": RESET + [
            {"type": "set_sort", "key": "created", "dir": "desc"},
            {"type": "set_filter", "kinds": ["image"], "unseen_only": True},
        ],
    },
    "hires-favorites": {
        "toast": "Favorite images, largest files first",
        "steps": RESET + [
            {"type": "set_sort", "key": "size", "dir": "desc"},
            {"type": "set_filter", "kinds": ["image"], "favourite_only": True},
        ],
    },
    "reset-workspace": {
        "toast": "Workspace reset",
        "steps": RESET + [
            {"type": "select", "mode": "clear"},
            {"type": "set_search", "query": ""},
            {"type": "set_sort", "key": "created", "dir": "desc"},
            {"type": "set_layout", "mode": "justified", "show_captions": True},
            {"type": "set_panels", "sidebar": True, "inspector": True, "filter_bar": True},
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
