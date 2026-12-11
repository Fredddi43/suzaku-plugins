#!/usr/bin/env python3
"""Library Stats Exporter: summarize Suzaku's live view and optionally write a report.

Protocol: Suzaku writes {"plugin_id", "action_id", "state"} to stdin and reads
{"toast", "actions"} from stdout. This hook never returns actions (an action's result
would replace the toast), so it is read-only with respect to the library.

Actions:
  summarize-view   toast-only summary of the current view
  export-markdown  also writes suzaku-view-<timestamp>.md
  export-json      also writes suzaku-view-<timestamp>.json (the raw state snapshot + summary)

Reports go to $SUZAKU_REPORT_DIR if set, otherwise <system temp dir>/suzaku-reports.
Works with the Python 3.8+ standard library on Windows, macOS and Linux.
"""
import json
import os
import sys
import tempfile
from datetime import datetime


def read_payload():
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        payload = {}
    return payload if isinstance(payload, dict) else {}


def as_dict(value):
    return value if isinstance(value, dict) else {}


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def summarize(state):
    filters = as_dict(state.get("filters"))
    folder = as_dict(state.get("active_folder"))
    total = as_int(state.get("total_items"))
    matching = as_int(state.get("matching_items"), total)
    selected = as_int(state.get("selected_count"), len(state.get("selected_ids") or []))
    active = []
    for key, label in (
        ("untagged_only", "untagged"),
        ("unsorted_only", "unsorted"),
        ("trash_view", "trash"),
        ("favourite_only", "favorites"),
        ("unseen_only", "unseen"),
    ):
        if filters.get(key):
            active.append(label)
    if filters.get("min_rating"):
        active.append(f"{filters['min_rating']}★+")
    for key in ("color", "orientation"):
        if filters.get(key):
            active.append(str(filters[key]).lower())
    if filters.get("extensions"):
        active.append("." + "/.".join(str(e) for e in filters["extensions"]))
    tag_preds = as_int(filters.get("tag_predicates"))
    if tag_preds:
        active.append(f"{tag_preds} tag rule(s)")
    if state.get("search_query"):
        active.append(f'search "{state["search_query"]}"')
    plugins = [p for p in state.get("plugins") or [] if isinstance(p, dict)]
    return {
        "library": state.get("library_name") or "Library",
        "view": state.get("active_view") or "Unknown",
        "folder": folder.get("name"),
        "folder_path": folder.get("path"),
        "total_items": total,
        "matching_items": matching,
        "share_pct": round(100.0 * matching / total, 1) if total else 0.0,
        "selected": selected,
        "filters": active,
        "sort": f"{state.get('sort_key', '?')} {state.get('sort_dir', '')}".strip(),
        "layout": state.get("layout_mode"),
        "plugins_enabled": sum(1 for p in plugins if p.get("enabled")),
        "plugins_total": len(plugins),
    }


def toast_line(s):
    where = s["folder"] or s["view"]
    line = f"{s['library']} · {where}: {s['matching_items']:,} of {s['total_items']:,} items ({s['share_pct']}%)"
    if s["selected"]:
        line += f", {s['selected']:,} selected"
    if s["filters"]:
        line += " · " + ", ".join(s["filters"])
    return line


def markdown(s, generated):
    rows = [
        ("Library", s["library"]),
        ("View", s["view"]),
        ("Folder", s["folder"] or "—"),
        ("Matching items", f"{s['matching_items']:,} of {s['total_items']:,} ({s['share_pct']}%)"),
        ("Selected", f"{s['selected']:,}"),
        ("Active filters", ", ".join(s["filters"]) or "none"),
        ("Sort", s["sort"]),
        ("Layout", s["layout"] or "—"),
        ("Plugins enabled", f"{s['plugins_enabled']} of {s['plugins_total']}"),
    ]
    out = [f"# Suzaku view report", "", f"Generated {generated}", "", "| | |", "|---|---|"]
    out += [f"| {k} | {str(v).replace('|', '/')} |" for k, v in rows]
    return "\n".join(out) + "\n"


def report_dir():
    base = os.environ.get("SUZAKU_REPORT_DIR") or os.path.join(tempfile.gettempdir(), "suzaku-reports")
    os.makedirs(base, exist_ok=True)
    return base


def main():
    payload = read_payload()
    action_id = str(payload.get("action_id") or "summarize-view")
    state = as_dict(payload.get("state"))
    s = summarize(state)
    toast = toast_line(s)
    if action_id in ("export-markdown", "export-json"):
        now = datetime.now()
        stamp = now.strftime("%Y%m%d-%H%M%S")
        try:
            folder = report_dir()
            if action_id == "export-markdown":
                path = os.path.join(folder, f"suzaku-view-{stamp}.md")
                body = markdown(s, now.isoformat(timespec="seconds"))
            else:
                path = os.path.join(folder, f"suzaku-view-{stamp}.json")
                body = json.dumps({"generated": now.isoformat(timespec="seconds"), "summary": s, "state": state},
                                  indent=2, ensure_ascii=False) + "\n"
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
            toast = f"Report saved: {path}"
        except OSError as err:
            toast = f"Could not write report ({err}); {toast}"
    json.dump({"toast": toast, "actions": []}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
