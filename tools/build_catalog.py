#!/usr/bin/env python3
"""Regenerate catalog.json from plugins/*/plugin.json. Run from anywhere: python3 tools/build_catalog.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/Fredddi43/suzaku-plugins"
RAW = "https://raw.githubusercontent.com/Fredddi43/suzaku-plugins/main"


def main():
    entries = []
    for manifest_path in sorted(ROOT.glob("plugins/*/plugin.json")):
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        folder = manifest_path.parent
        rel = folder.relative_to(ROOT).as_posix()
        files = sorted(
            p.relative_to(folder).as_posix()
            for p in folder.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
        requires = sorted({a["command"][0] for a in m.get("actions", []) if a.get("command")})
        entries.append({
            "id": m["id"],
            "name": m["name"],
            "version": m["version"],
            "author": m["author"],
            "path": rel,
            "capabilities": m.get("capabilities", []),
            "description": m["description"],
            "manifest_url": f"{RAW}/{rel}/plugin.json",
            "files": [{"path": f, "url": f"{RAW}/{rel}/{f}"} for f in files],
            "requires": requires,
        })
    catalog = {
        "$schema": "./schema/catalog.schema.json",
        "catalog_version": 1,
        "repository": REPO,
        "plugins": entries,
    }
    (ROOT / "catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"catalog.json: {len(entries)} plugins")


if __name__ == "__main__":
    main()
