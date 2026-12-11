#!/usr/bin/env python3
"""Validate every manifest, the catalog, and every script hook.

Needs `pip install jsonschema` (4.x). Checks:
  1. plugins/*/plugin.json against schema/plugin.schema.json (strict AppAction shapes)
  2. folder name == manifest id, every command's script file exists
  3. catalog.json against schema/catalog.schema.json and in sync with the manifests
  4. every command hook, run exactly as Suzaku runs it (plugin folder as cwd, JSON on stdin),
     exits 0 within 10 s and prints {toast, actions} whose actions match the AppAction schema;
     also with empty stdin and with a payload missing `state`
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_STATE = {
    "library_name": "Reference Library", "total_items": 48213, "matching_items": 1290,
    "active_view": "AllItems", "active_folder": {"id": 7, "name": "Poses", "item_count": 1290, "path": ["Art", "Poses"]},
    "search_query": "", "layout_mode": "Justified", "grid_columns": 5, "sort_key": "CreatedAt", "sort_dir": "Desc",
    "dark_theme": True, "subfolders_expanded": False, "selected_item": 101, "selected_count": 120,
    "selected_ids": list(range(101, 165)),
    "viewer": {"open": False, "fullscreen": False, "zoom": 1.0, "loupe_active": False, "loupe_zoom": 2.5,
               "wheel_mode": "Zoom", "preload_radius": 2},
    "filters": {"untagged_only": False, "unsorted_only": False, "trash_view": False, "favourite_only": True,
                "unseen_only": False, "min_rating": 4, "color": "Blue", "orientation": "Portrait",
                "extensions": ["png", "webp"], "tag_predicates": 2},
    "panels": {"sidebar_open": True, "inspector_open": True, "assistant_open": False, "filter_bar_open": True,
               "settings_open": False},
    "plugins": [{"id": "curation-sprint", "name": "Curation Sprint", "version": "1.0.0", "enabled": True, "actions": []}],
}


def main():
    errors, checks = [], 0
    plugin_schema = json.loads((ROOT / "schema/plugin.schema.json").read_text(encoding="utf-8"))
    catalog_schema = json.loads((ROOT / "schema/catalog.schema.json").read_text(encoding="utf-8"))
    pv, cv = Draft202012Validator(plugin_schema), Draft202012Validator(catalog_schema)
    hook_v = Draft202012Validator({**plugin_schema, "$ref": "#/$defs/hook_response", "required": [], "properties": {}, "additionalProperties": True})
    Draft202012Validator.check_schema(plugin_schema)
    Draft202012Validator.check_schema(catalog_schema)
    manifests = {}
    for mp in sorted(ROOT.glob("plugins/*/plugin.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        manifests[m.get("id")] = (mp.parent, m)
        for e in pv.iter_errors(m):
            errors.append(f"{mp.relative_to(ROOT)}: {e.json_path}: {e.message[:200]}")
        if mp.parent.name != m.get("id"):
            errors.append(f"{mp.relative_to(ROOT)}: folder name != id")
        checks += 1
        for a in m.get("actions", []):
            cmd = a.get("command") or []
            if not cmd:
                continue
            for arg in cmd[1:]:
                if arg.endswith(".py") and not (mp.parent / arg).is_file():
                    errors.append(f"{m['id']}#{a['id']}: missing script {arg}")
            program = shutil.which(cmd[0]) or shutil.which("python3") or sys.executable
            payloads = [
                ("full", json.dumps({"plugin_id": m["id"], "action_id": a["id"], "state": SAMPLE_STATE})),
                ("no-selection", json.dumps({"plugin_id": m["id"], "action_id": a["id"],
                                             "state": {**SAMPLE_STATE, "selected_count": 0, "selected_ids": [], "selected_item": None}})),
                ("no-state", json.dumps({"plugin_id": m["id"], "action_id": a["id"]})),
                ("empty-stdin", ""),
            ]
            with tempfile.TemporaryDirectory() as report_dir:
                for label, body in payloads:
                    checks += 1
                    tag = f"{m['id']}#{a['id']} [{label}]"
                    try:
                        r = subprocess.run([program, *cmd[1:]], cwd=mp.parent, input=body, capture_output=True,
                                           text=True, timeout=10, env={"SUZAKU_REPORT_DIR": report_dir,
                                                                       "PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
                    except subprocess.TimeoutExpired:
                        errors.append(f"{tag}: timed out")
                        continue
                    if r.returncode != 0:
                        errors.append(f"{tag}: exit {r.returncode}: {r.stderr.strip()[:300]}")
                        continue
                    try:
                        out = json.loads(r.stdout)
                    except ValueError as err:
                        errors.append(f"{tag}: invalid JSON ({err}): {r.stdout[:200]}")
                        continue
                    if not isinstance(out.get("toast"), str) or not isinstance(out.get("actions"), list):
                        errors.append(f"{tag}: missing toast/actions")
                    for e in hook_v.iter_errors(out):
                        errors.append(f"{tag}: {e.json_path}: {e.message[:200]}")
                    if m["id"] == "batch-tag-cleanup":
                        for act in out.get("actions", []):
                            mark = json.loads((mp.parent / "rules.json").read_text(encoding="utf-8")).get("mark_tag") or ""
                            if act.get("add_tags", []) != ([mark] if mark else []):
                                errors.append(f"{tag}: must add only the mark tag, got {act.get('add_tags')}")
                            if "item_ids" in act:
                                errors.append(f"{tag}: must target the live selection (no item_ids)")
                    print(f"  {tag}: {len(out.get('actions', []))} action(s) · {out.get('toast', '')[:110]}")
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    checks += 1
    for e in cv.iter_errors(catalog):
        errors.append(f"catalog.json: {e.json_path}: {e.message[:200]}")
    listed = {p["id"]: p for p in catalog.get("plugins", [])}
    if set(listed) != set(manifests):
        errors.append(f"catalog.json out of sync: {sorted(set(listed) ^ set(manifests))}")
    for pid, (folder, m) in manifests.items():
        entry = listed.get(pid)
        if not entry:
            continue
        for key in ("name", "version", "author", "description", "capabilities"):
            if entry.get(key) != m.get(key, []):
                errors.append(f"catalog.json: {pid}.{key} differs from plugin.json (run tools/build_catalog.py)")
        for f in entry.get("files", []):
            if not (folder / f["path"]).is_file():
                errors.append(f"catalog.json: {pid} lists missing file {f['path']}")
    for e in errors:
        print("ERR", e)
    print(f"{checks} checks, {len(manifests)} plugins, {len(errors)} error(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
