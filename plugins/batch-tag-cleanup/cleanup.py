#!/usr/bin/env python3
"""Batch Tag Cleanup: apply a user-editable alias/removal rule set to the selection.

Protocol: Suzaku writes {"plugin_id", "action_id", "state"} to stdin and reads
{"toast", "actions"} from stdout.

Suzaku's state snapshot has no per-item tag data, so this hook cannot inspect tags
itself. It works from rules.json (next to this script) and emits one `mutate_items`
action WITHOUT item_ids, which Suzaku applies to the live selection. The snapshot's
`selected_ids` is capped at 64 entries, so passing it would silently drop items.

Actions:
  preview-rules   reports what apply-rules would do; changes nothing
  apply-rules     adds canonical tags, removes alias/retired tags, adds the mark tag
  mark-cleaned    only adds the mark tag (e.g. after a manual pass)

It never trashes, renames or rates anything.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")
MIN_TAG_LEN = 4  # shorter names are too likely to prefix-match an unrelated tag on removal


def read_payload():
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        payload = {}
    return payload if isinstance(payload, dict) else {}


def clean(name):
    return str(name).strip().lstrip("#").strip() if isinstance(name, (str, int, float)) else ""


def load_rules():
    """Return (add, remove, mark, skipped, error). Never raises."""
    try:
        with open(RULES_PATH, encoding="utf-8") as fh:
            rules = json.load(fh)
    except (OSError, ValueError) as err:
        return [], [], "", [], f"rules.json unreadable: {err}"
    if not isinstance(rules, dict):
        return [], [], "", [], "rules.json must be a JSON object"
    add, remove, skipped = [], [], []
    aliases = rules.get("aliases") if isinstance(rules.get("aliases"), dict) else {}
    for old, new in aliases.items():
        old, new = clean(old), clean(new)
        if not old or not new or old.lower() == new.lower():
            continue
        if len(old) < MIN_TAG_LEN:
            skipped.append(old)
            continue
        remove.append(old)
        add.append(new)
    for tag in rules.get("remove") or []:
        tag = clean(tag)
        if not tag:
            continue
        if len(tag) < MIN_TAG_LEN:
            skipped.append(tag)
            continue
        remove.append(tag)
    mark = clean(rules.get("mark_tag") or "")

    def dedupe(seq):
        seen, out = set(), []
        for t in seq:
            if t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
        return out

    add = dedupe(add)
    # Never remove a tag that the same rule set adds back, or one whose name is a prefix of an
    # added tag: if the exact tag does not exist, Suzaku's prefix fallback would hit the new tag.
    keep = [a.lower() for a in add] + ([mark.lower()] if mark else [])
    kept = []
    for t in dedupe(remove):
        if any(k.startswith(t.lower()) for k in keep):
            skipped.append(t)
        else:
            kept.append(t)
    remove = kept
    return add, remove, mark, skipped, None


def selected_count(state):
    try:
        return int(state.get("selected_count"))
    except (TypeError, ValueError):
        ids = state.get("selected_ids") or []
        return len(ids) if isinstance(ids, list) else 0


def main():
    payload = read_payload()
    action_id = str(payload.get("action_id") or "preview-rules")
    state = payload.get("state") if isinstance(payload.get("state"), dict) else {}
    count = selected_count(state)
    add, remove, mark, skipped, error = load_rules()
    actions = []

    if error:
        toast = f"Tag cleanup: {error}"
    elif action_id == "preview-rules":
        parts = [f"{len(add)} canonical tag(s) to add", f"{len(remove)} tag(s) to remove"]
        if mark:
            parts.append(f"mark with '{mark}'")
        toast = f"Tag cleanup preview for {count:,} selected item(s): " + ", ".join(parts)
        if remove:
            toast += " · remove: " + ", ".join(remove[:6]) + (" …" if len(remove) > 6 else "")
        if skipped:
            toast += f" · skipped (too short or prefix of an added tag): {', '.join(skipped)}"
    elif action_id in ("apply-rules", "mark-cleaned"):
        if count == 0:
            toast = "Tag cleanup: select one or more items first"
        else:
            step = {"type": "mutate_items"}
            if action_id == "apply-rules":
                step["add_tags"] = add + ([mark] if mark else [])
                step["remove_tags"] = remove
            else:
                step["add_tags"] = [mark] if mark else []
            if step.get("add_tags") or step.get("remove_tags"):
                actions.append(step)
                toast = f"Tag cleanup applied to {count:,} item(s)"
            else:
                toast = "Tag cleanup: rules.json has nothing to apply"
    else:
        toast = f"Tag cleanup: unknown action `{action_id}`"

    json.dump({"toast": toast, "actions": actions}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
