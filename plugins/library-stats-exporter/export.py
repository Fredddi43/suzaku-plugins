#!/usr/bin/env python3
import json
import sys


def main() -> None:
    payload = json.load(sys.stdin)
    state = payload.get("state", {})
    total = state.get("total_items", 0)
    selected = len(state.get("selected_ids", []))
    view = state.get("active_view", "library")
    out = {
        "toast": f"View {view}: {total:,} items ({selected} selected)",
        "actions": [],
    }
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
