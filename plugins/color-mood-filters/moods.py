#!/usr/bin/env python3
"""Color & Mood Filters: curated visual shortcuts for Suzaku.

Reads {"plugin_id", "action_id", "state"} on stdin, writes {"toast", "actions"} on stdout.
Color moods use Suzaku's built-in dominant-color buckets
(red, orange, yellow, green, cyan, blue, purple, pink, mono).
"""
import json
import sys

RESET = [{"type": "navigate", "target": "all"}, {"type": "clear_filters"}]

MACROS = {
    "high-rating-portraits": {
        "toast": "High-rating portraits",
        "steps": RESET + [
            {"type": "set_sort", "key": "rating", "dir": "desc"},
            {"type": "set_filter", "orientation": "portrait", "min_rating": 4},
        ],
    },
    "landscape-cinematography": {
        "toast": "Landscape cinematography",
        "steps": RESET + [
            {"type": "set_layout", "mode": "justified"},
            {"type": "set_filter", "kinds": ["image", "video"], "orientation": "landscape", "min_rating": 3},
        ],
    },
    "gif-loop-deck": {
        "toast": "GIF loop deck",
        "steps": RESET + [
            {"type": "set_layout", "mode": "grid"},
            {"type": "set_filter", "kinds": ["animated_image"]},
        ],
    },
    "golden-hour": {
        "toast": "Golden hour (warm orange tones)",
        "steps": RESET + [{"type": "set_filter", "color": "orange"}],
    },
    "deep-blue": {
        "toast": "Deep blue mood",
        "steps": RESET + [{"type": "set_filter", "color": "blue"}],
    },
    "noir-mono": {
        "toast": "Noir (monochrome)",
        "steps": RESET + [{"type": "set_filter", "color": "mono"}],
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
