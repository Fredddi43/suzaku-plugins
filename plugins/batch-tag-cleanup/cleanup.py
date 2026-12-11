#!/usr/bin/env python3
"""Batch Tag Cleanup: strip retired tags from the selection using an editable rules.json.

Protocol: Suzaku writes {"plugin_id", "action_id", "state"} to stdin and reads
{"toast", "actions"} from stdout.

Suzaku's state snapshot has no per-item tag data, so this hook cannot see which item has
which tag. That is why it only REMOVES tags (removing a tag an item lacks is a no-op) and
never adds replacement tags: one mutate_items for the whole selection would add the
replacement to items that never had the old tag. The only tag it adds is the optional
mark tag, which by design goes on every item you cleaned.

It emits one `mutate_items` action WITHOUT item_ids, which Suzaku applies to the live
selection (the snapshot's `selected_ids` is capped at 64 entries, so passing it would
silently drop items).

Actions:
  preview-rules   reports what apply-rules would do; changes nothing
  apply-rules     removes the retired tags and adds the mark tag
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
    """Return (remove, mark, skipped, error). Never raises."""
    try:
        with open(RULES_PATH, encoding="utf-8") as fh:
            rules = json.load(fh)
    except (OSError, ValueError) as err:
        return [], "", [], f"rules.json unreadable: {err}"
    if not isinstance(rules, dict):
        return [], "", [], "rules.json must be a JSON object"
    mark = clean(rules.get("mark_tag") or "")
    raw_remove = rules.get("remove") if isinstance(rules.get("remove"), list) else []
    remove, skipped, seen = [], [], set()
    for tag in raw_remove:
        tag = clean(tag)
        if not tag or tag.lower() in seen:
            continue
        seen.add(tag.lower())
        # Too short, or a prefix of the mark tag: if the exact tag does not exist, Suzaku's
        # prefix fallback could remove an unrelated tag or the mark tag just added.
        if len(tag) < MIN_TAG_LEN or (mark and mark.lower().startswith(tag.lower())):
            skipped.append(tag)
            continue
        remove.append(tag)
    return remove, mark, skipped, None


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
    remove, mark, skipped, error = load_rules()
    actions = []

    if error:
        toast = f"Tag cleanup: {error}"
    elif action_id == "preview-rules":
        toast = f"Tag cleanup preview for {count:,} selected item(s): remove {len(remove)} tag(s)"
        if remove:
            toast += " (" + ", ".join(remove[:6]) + (" …" if len(remove) > 6 else "") + ")"
        if mark:
            toast += f", then mark with '{mark}'"
        if skipped:
            toast += f" · skipped (too short or prefix of the mark tag): {', '.join(skipped)}"
    elif action_id in ("apply-rules", "mark-cleaned"):
        step = {"type": "mutate_items", "add_tags": [mark] if mark else []}
        if action_id == "apply-rules":
            step["remove_tags"] = remove
        if count == 0:
            toast = "Tag cleanup: select one or more items first"
        elif not step["add_tags"] and not step.get("remove_tags"):
            toast = "Tag cleanup: rules.json has nothing to apply"
        else:
            actions.append(step)
            toast = f"Tag cleanup applied to {count:,} item(s)"
    else:
        toast = f"Tag cleanup: unknown action `{action_id}`"

    json.dump({"toast": toast, "actions": actions}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
