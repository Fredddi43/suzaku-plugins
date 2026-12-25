#!/usr/bin/env python3
"""Validate every manifest, every WebAssembly module and the catalog.

Needs `pip install jsonschema` (4.x). Checks:
  1. plugins/*/plugin.json against schema/plugin.schema.json (strict AppAction shapes for every
     `action` and every step of `actions`; exactly one of action / actions / wasm per action)
  2. folder name == manifest id; no `.py` (or other script) files anywhere under plugins/
  3. every `wasm` module: a regular file inside the plugin folder, `\\0asm` version 1 magic,
     under 4 MiB, no imports at all, exports memory / suzaku_alloc / suzaku_run, and shipped
     with its Rust source (Cargo.toml + src/lib.rs); `WasmModule` declared iff a wasm action exists
  4. catalog.json against schema/catalog.schema.json and in sync with the manifests

With `--suzaku <checkout>` (alias `--phoenix`) it also runs every wasm action in Suzaku's real
sandbox (`phoenix-wasm`'s run_plugin example) with several payloads and validates each reply
against the hook_response schema.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/Fredddi43/suzaku-plugins/main"
MAX_WASM_BYTES = 4 * 1024 * 1024
SCRIPT_SUFFIXES = {".py", ".pyc", ".sh", ".js", ".ts", ".rb", ".pl", ".ps1", ".bat", ".cmd"}
REQUIRED_EXPORTS = {"memory", "suzaku_alloc", "suzaku_run"}
SAMPLE_STATE = {
    "library_name": "Reference Library", "total_items": 48213, "matching_items": 1290,
    "active_view": "AllItems", "active_folder": {"id": 7, "name": "Poses", "item_count": 1290, "path": ["Art", "Poses"]},
    "search_query": "dancer", "layout_mode": "Justified", "grid_columns": 5, "sort_key": "CreatedAt", "sort_dir": "Desc",
    "dark_theme": True, "subfolders_expanded": False, "selected_item": 101, "selected_count": 120,
    "selected_ids": list(range(101, 165)),
    "viewer": {"open": False, "fullscreen": False, "zoom": 1.0, "loupe_active": False, "loupe_zoom": 2.5,
               "wheel_mode": "Zoom", "preload_radius": 2},
    "filters": {"untagged_only": False, "unsorted_only": False, "trash_view": False, "favourite_only": True,
                "unseen_only": False, "min_rating": 4, "color": "Blue", "orientation": "Portrait",
                "extensions": ["png", "webp"], "tag_predicates": 2},
    "panels": {"sidebar_open": True, "inspector_open": True, "assistant_open": False, "filter_bar_open": True,
               "settings_open": False},
    "plugins": [{"id": "curation-sprint", "name": "Curation Sprint", "version": "2.0.0", "enabled": True, "actions": []}],
}


def leb128(buf, pos):
    result = shift = 0
    while True:
        if pos >= len(buf):
            raise ValueError("truncated LEB128")
        byte = buf[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, pos
        shift += 7


def wasm_sections(buf):
    """Return (import_count, export_names) of a WebAssembly binary."""
    pos, imports, exports = 8, 0, set()
    while pos < len(buf):
        sec_id = buf[pos]
        size, pos = leb128(buf, pos + 1)
        body, pos = buf[pos:pos + size], pos + size
        if len(body) != size:
            raise ValueError("truncated section")
        if sec_id == 2:
            imports, _ = leb128(body, 0)
        elif sec_id == 7:
            count, p = leb128(body, 0)
            for _ in range(count):
                n, p = leb128(body, p)
                exports.add(body[p:p + n].decode("utf-8"))
                p += n + 1  # name, kind byte
                _, p = leb128(body, p)  # index
    return imports, exports


def check_wasm(folder, rel, tag):
    errors = []
    if rel.startswith("/") or ".." in Path(rel).parts or not rel.endswith(".wasm"):
        return [f"{tag}: unsafe wasm path {rel!r}"]
    path = folder / rel
    if path.is_symlink() or not path.is_file():
        return [f"{tag}: wasm module {rel} missing or not a regular file"]
    buf = path.read_bytes()
    if buf[:8] != b"\0asm\x01\0\0\0":
        errors.append(f"{tag}: {rel} lacks the \\0asm version-1 header")
        return errors
    if len(buf) >= MAX_WASM_BYTES:
        errors.append(f"{tag}: {rel} is {len(buf)} bytes (limit {MAX_WASM_BYTES})")
    try:
        imports, exports = wasm_sections(buf)
    except (ValueError, UnicodeDecodeError) as err:
        return errors + [f"{tag}: {rel} is malformed: {err}"]
    if imports:
        errors.append(f"{tag}: {rel} has {imports} import(s); the Suzaku sandbox allows none")
    missing = REQUIRED_EXPORTS - exports
    if missing:
        errors.append(f"{tag}: {rel} does not export {sorted(missing)}")
    for src in ("Cargo.toml", "src/lib.rs"):
        if not (folder / src).is_file():
            errors.append(f"{tag}: ships {rel} without its Rust source {src}")
    return errors


def run_in_sandbox(phoenix, wasm, payload):
    r = subprocess.run(
        ["cargo", "run", "-q", "--release", "--manifest-path", str(phoenix / "Cargo.toml"), "-p", "phoenix-wasm",
         "--example", "run_plugin", "--", str(wasm), payload],
        capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}: {r.stderr.strip()[-400:]}")
    outs = []
    for line in r.stdout.splitlines():
        m = re.match(r"^\[(cold|warm) [^\]]*\] (.*)$", line)
        if m:
            outs.append(json.loads(m.group(2)))
    if len(outs) != 2 or outs[0] != outs[1]:
        raise RuntimeError(f"expected identical cold/warm replies, got: {r.stdout[:400]}")
    return outs[0]


def is_safe_rel_path(rel):
    if not rel or rel.startswith("/") or "\\" in rel:
        return False
    parts = Path(rel).parts
    return bool(parts) and all(part not in ("", ".", "..") for part in parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suzaku", "--phoenix", dest="suzaku", type=Path,
                    help="Suzaku checkout: also run every wasm action in its sandbox")
    args = ap.parse_args()

    errors, checks = [], 0
    plugin_schema = json.loads((ROOT / "schema/plugin.schema.json").read_text(encoding="utf-8"))
    catalog_schema = json.loads((ROOT / "schema/catalog.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(plugin_schema)
    Draft202012Validator.check_schema(catalog_schema)
    pv, cv = Draft202012Validator(plugin_schema), Draft202012Validator(catalog_schema)
    hook_v = Draft202012Validator({**plugin_schema, "$ref": "#/$defs/hook_response", "required": [],
                                   "properties": {}, "additionalProperties": True})

    symlinks = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "plugins").rglob("*")
                      if p.is_symlink())
    checks += 1
    for s in symlinks:
        errors.append(f"{s}: symlinks are not allowed under plugins/")

    scripts = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "plugins").rglob("*")
                     if p.is_file() and p.suffix.lower() in SCRIPT_SUFFIXES)
    checks += 1
    for s in scripts:
        errors.append(f"{s}: script files are not allowed under plugins/ (use actions or a wasm module)")

    manifests, wasm_actions = {}, []
    for mp in sorted(ROOT.glob("plugins/*/plugin.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        manifests[m.get("id")] = (mp.parent, m)
        checks += 1
        for e in pv.iter_errors(m):
            errors.append(f"{mp.relative_to(ROOT)}: {e.json_path}: {e.message[:200]}")
        if mp.parent.name != m.get("id"):
            errors.append(f"{mp.relative_to(ROOT)}: folder name != id")
        ids = [a.get("id") for a in m.get("actions", [])]
        if len(ids) != len(set(ids)):
            errors.append(f"{m.get('id')}: duplicate action ids")
        has_wasm = False
        for a in m.get("actions", []):
            tag = f"{m.get('id')}#{a.get('id')}"
            steps = a.get("actions") or ([a["action"]] if a.get("action") else [])
            checks += len(steps)
            if a.get("wasm"):
                has_wasm = True
                checks += 1
                errors.extend(check_wasm(mp.parent, a["wasm"], tag))
                wasm_actions.append((m["id"], a["id"], mp.parent / a["wasm"]))
        if has_wasm != ("WasmModule" in m.get("capabilities", [])):
            errors.append(f"{m.get('id')}: declare WasmModule exactly when an action uses wasm")

    if args.suzaku:
        payloads = [
            ("full", {"state": SAMPLE_STATE}),
            ("empty-view", {"state": {**SAMPLE_STATE, "matching_items": 0}}),
            ("two-selected", {"state": {**SAMPLE_STATE, "selected_item": None, "selected_count": 2, "selected_ids": [7, 9]}}),
            ("no-selection", {"state": {**SAMPLE_STATE, "selected_count": 0, "selected_ids": [], "selected_item": None}}),
            ("no-state", {}),
        ]
        for pid, aid, wasm in wasm_actions:
            for label, extra in payloads:
                checks += 1
                tag = f"{pid}#{aid} [{label}]"
                try:
                    out = run_in_sandbox(args.suzaku, wasm, json.dumps({"plugin_id": pid, "action_id": aid, **extra}))
                except (RuntimeError, ValueError, subprocess.TimeoutExpired) as err:
                    errors.append(f"{tag}: {err}")
                    continue
                if not isinstance(out.get("toast"), str) or not isinstance(out.get("actions"), list):
                    errors.append(f"{tag}: missing toast/actions")
                for e in hook_v.iter_errors(out):
                    errors.append(f"{tag}: {e.json_path}: {e.message[:200]}")
                for act in out.get("actions", []):
                    if "item_ids" in act:
                        errors.append(f"{tag}: must target the live selection (no item_ids)")
                print(f"  {tag}: {len(out.get('actions', []))} action(s) · {out.get('toast', '')[:140]}")
        for pid, _, wasm in {(p, None, w) for p, _, w in wasm_actions}:
            checks += 1
            try:
                out = run_in_sandbox(args.suzaku, wasm, "")
                print(f"  {pid} [empty input]: {out.get('toast', '')[:100]}")
            except (RuntimeError, ValueError) as err:
                errors.append(f"{pid} [empty input]: {err}")

    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    checks += 1
    for e in cv.iter_errors(catalog):
        errors.append(f"catalog.json: {e.json_path}: {e.message[:200]}")
    catalog_plugins = catalog.get("plugins", [])
    catalog_ids = [p.get("id") for p in catalog_plugins if isinstance(p, dict)]
    if len(catalog_ids) != len(set(catalog_ids)):
        errors.append("catalog.json: duplicate plugin ids")
    if all(isinstance(i, str) for i in catalog_ids) and catalog_ids != sorted(catalog_ids):
        errors.append("catalog.json: plugins must be sorted by id (run tools/build_catalog.py)")
    listed = {p["id"]: p for p in catalog_plugins if isinstance(p, dict) and isinstance(p.get("id"), str)}
    if set(listed) != set(manifests):
        errors.append(f"catalog.json out of sync: {sorted(set(listed) ^ set(manifests))}")
    for pid, (folder, m) in manifests.items():
        entry = listed.get(pid)
        if not entry:
            continue
        expected_rel = f"plugins/{pid}"
        if entry.get("path") != expected_rel or not is_safe_rel_path(entry.get("path", "")):
            errors.append(f"catalog.json: {pid}.path must be {expected_rel!r}")
        expected_manifest_url = f"{RAW}/{expected_rel}/plugin.json"
        if entry.get("manifest_url") != expected_manifest_url:
            errors.append(f"catalog.json: {pid}.manifest_url must be {expected_manifest_url!r}")
        for key in ("name", "version", "author", "description", "capabilities"):
            if entry.get(key) != m.get(key, []):
                errors.append(f"catalog.json: {pid}.{key} differs from plugin.json (run tools/build_catalog.py)")
        folder_resolved = folder.resolve()
        for fobj in entry.get("files", []):
            checks += 1
            fpath = fobj.get("path", "")
            furl = fobj.get("url", "")
            if not is_safe_rel_path(fpath):
                errors.append(f"catalog.json: {pid} has unsafe file path {fpath!r}")
                continue
            disk_path = folder / fpath
            if disk_path.is_symlink() or not disk_path.is_file():
                errors.append(f"catalog.json: {pid} file {fpath!r} does not exist as a regular file on disk")
                continue
            try:
                disk_path.resolve().relative_to(folder_resolved)
            except ValueError:
                errors.append(f"catalog.json: {pid} file {fpath!r} escapes plugin directory")
                continue
            expected_url = f"{RAW}/{expected_rel}/{fpath}"
            if furl != expected_url:
                errors.append(f"catalog.json: {pid} file {fpath!r} url must be {expected_url!r}")
        on_disk = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
        if sorted(f["path"] for f in entry.get("files", [])) != on_disk:
            errors.append(f"catalog.json: {pid} file list differs from the folder (run tools/build_catalog.py)")

    for e in errors:
        print("ERR", e)
    print(f"{checks} checks, {len(manifests)} plugins, {len(wasm_actions)} wasm actions, {len(errors)} error(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
