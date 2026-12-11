# suzaku-plugins

Plugin catalog, manifest schema and tooling for **Suzaku Desktop**. Every plugin here is
original code written for Suzaku's own `plugin.json` format and `AppAction` engine.

## Plugins

| Plugin | Version | Capabilities | What it does | Needs |
|---|---|---|---|---|
| [`comfyui-prompt-tagger`](plugins/comfyui-prompt-tagger) | 1.1.0 | AutoTagger, InspectorPanel, ContextMenu | Runs the prompt extractor / auto-tagger on the selection; flags items for prompt review | — |
| [`quick-triage-macros`](plugins/quick-triage-macros) | 1.1.0 | BatchMacro, ToolbarAction, CommandHook | Untagged triage, unseen queue (0★ first), 4★+ favorites, videos by size, portrait reference pack, unsorted inbox | python3 |
| [`curation-sprint`](plugins/curation-sprint) | 1.0.0 | BatchMacro, ToolbarAction, ContextMenu, CommandHook | Unseen videos/images, favorite images by file size, mark selection reviewed, clear & reset workspace | python3 |
| [`color-mood-filters`](plugins/color-mood-filters) | 1.0.0 | ToolbarAction, BatchMacro, CommandHook | High-rating portraits, landscape cinematography, GIF loop deck, recent imports, golden hour / deep blue / noir color moods | python3 |
| [`library-stats-exporter`](plugins/library-stats-exporter) | 1.1.0 | CommandHook, ToolbarAction | Toast summary of the current view; optional Markdown or JSON report | python3 |
| [`batch-tag-cleanup`](plugins/batch-tag-cleanup) | 1.0.0 | CommandHook, ContextMenu, InspectorPanel | Strips retired tags listed in an editable `rules.json` from the selection and marks it (remove-only) | python3 |
| [`nord-arctic-theme`](plugins/nord-arctic-theme) | 1.1.0 | ThemeOverride | Polar slate surfaces, frost-cyan accent | — |
| [`tokyo-night-theme`](plugins/tokyo-night-theme) | 1.0.0 | ThemeOverride | Deep indigo ink, sakura-pink accent, cyan fills | — |
| [`catppuccin-mocha-theme`](plugins/catppuccin-mocha-theme) | 1.0.0 | ThemeOverride | Warm espresso surfaces, lavender accent, mauve fills | — |
| [`solarized-studio-theme`](plugins/solarized-studio-theme) | 1.0.0 | ThemeOverride | Low-fatigue deep teal, amber accent, teal fills | — |

The theme palettes are original color choices inspired by the moods their names suggest; they
do not reuse the hex values of the similarly named editor themes.

[`catalog.json`](catalog.json) lists every plugin with its id, name, version, path,
capabilities, description, raw `manifest_url` and the raw URL of every file in the plugin folder.
Suzaku does not read the catalog yet; it is there for browsing and for a future in-app installer.

## Install

Suzaku loads plugins from `<data_dir>/plugins/<plugin-id>/plugin.json` (the folder next to
Suzaku's library database).

1. In Suzaku, open **Settings → Plugins → Open Plugins Folder**. This creates the folder (with an
   `example-macro` template) and reveals it.
2. Copy a whole plugin folder from `plugins/` into it, e.g. `plugins/curation-sprint/` →
   `<data_dir>/plugins/curation-sprint/`. Script plugins need their `.py` files (and
   `batch-tag-cleanup` its `rules.json`) next to `plugin.json`.
3. Click **Reload** in Settings → Plugins.
4. Turn the plugin on. Every installed plugin starts **disabled** until you enable it.

Planned, not in Suzaku yet: **Install from URL** and **Install from File / Folder** buttons.

### Script hooks and Python

Plugins with the `CommandHook` badge run `python3 <script>.py` (Python 3.8+, standard library
only) with the plugin folder as the working directory. `python3` must be on Suzaku's `PATH`.
On Windows the interpreter is often only `python` or `py`; if so, change `"python3"` to `"py"`
in that plugin's `plugin.json` and click Reload. Script hooks are never run when the request
comes from MCP; declarative actions are.

### Themes

`accent` and `accent_fill` apply in light and dark appearance; `bg`, `surface`, `sidebar` and
`card` only apply in dark appearance. If several theme plugins are enabled, the last one loaded
wins, so enable one at a time.

## Where actions show up

Capabilities are per plugin, not per action. Every action of an enabled plugin appears on every
surface the plugin declares:

| Capability | Effect in Suzaku |
|---|---|
| `ToolbarAction` | Actions listed in the toolbar's plugin-actions menu |
| `ContextMenu` | Actions in the item right-click menu (titled `Plugin: Action` when a plugin has several) |
| `InspectorPanel` | Buttons in the Inspector's PLUGINS section |
| `ThemeOverride` | Badge only; the `theme_override` block is applied whenever the plugin is enabled |
| `AutoTagger`, `BatchMacro`, `CommandHook` | Badges shown in Settings → Plugins |

All actions can also be run from Settings → Plugins and the Assistant. MCP (`manage_plugin`) can run declarative actions only, never script hooks.

## Writing a plugin

```json
{
  "$schema": "../../schema/plugin.schema.json",
  "id": "my-plugin",
  "name": "My Plugin",
  "version": "1.0.0",
  "author": "You",
  "description": "What it does.",
  "capabilities": ["ToolbarAction", "BatchMacro"],
  "actions": [
    {
      "id": "best-portraits",
      "label": "Best Portraits",
      "description": "4★+ portrait items.",
      "action": { "type": "set_filter", "min_rating": 4, "orientation": "portrait" }
    }
  ]
}
```

- `id`: lowercase letters, digits, `-` and `_`; make the folder name match it.
- Each action has either `action` (one declarative `AppAction`) or `command` (a script hook).
- Suzaku skips a manifest that does not parse, without an error message. A misspelled `AppAction`
  key (e.g. `favorite_only`) is silently ignored. Run `tools/validate.py` before publishing.

### Script hook protocol

Suzaku runs `command` (`["python3", "hook.py"]`) in a background thread, writes this to stdin:

```json
{ "plugin_id": "my-plugin", "action_id": "best-portraits", "state": { "...": "live state snapshot" } }
```

and reads this from stdout:

```json
{ "toast": "Done", "actions": [ { "type": "clear_filters" }, { "type": "set_filter", "unseen_only": true } ] }
```

- 10-second timeout. A non-zero exit shows the stderr in the toast.
- `actions` run in order. Each action's result message replaces the toast, so a hook that only
  reports should return `"actions": []`. If any action in the list is invalid, the whole list is
  dropped. `manage_plugin` actions returned by hooks are ignored.
- `state` keys: `library_name`, `total_items`, `matching_items`, `active_view`, `active_folder`
  (`id`, `name`, `item_count`, `path`), `search_query`, `layout_mode`, `grid_columns`,
  `sort_key`, `sort_dir`, `dark_theme`, `subfolders_expanded`, `selected_item`,
  `selected_count`, `selected_ids` (first 64 only), `viewer`, `filters`, `panels`, `plugins`.
  It has no per-item tags, names or sizes. To act on the selection, omit `item_ids`.

### `AppAction` reference

Internally tagged by `"type"`. Optional fields can be left out.

| `type` | Fields |
|---|---|
| `get_app_state` | — |
| `navigate` | `target`: `all`, `recent`, `unsorted`, `untagged`, `trash`, `duplicates`, `tags`, `back`, `forward`, `folder:<id or name>`, `smart:<id or name>` |
| `set_search` | `query` (empty string clears) |
| `clear_filters` | — |
| `set_filter` | `add_tags`, `remove_tags`, `exclude_tags` (tag names); `min_rating` 1–5; `kinds` (`image`, `video`, `gif`/`animated_image`, `other`); `extensions`; `color` (`red`, `orange`, `yellow`, `green`, `cyan`, `blue`, `purple`, `pink`, `mono`); `orientation` (`portrait`, `landscape`, `square`); `favourite_only`, `unseen_only`, `include_subfolders` (bool). Adds to the current filters; send `clear_filters` first for a clean view. |
| `set_sort` | `key`: `created`, `modified`, `name`, `size`, `rating`, `random`; `dir`: `asc` / `desc` |
| `set_layout` | `mode` (`justified`, `grid`, `masonry`, `list`), `columns` 2–10, `show_captions`, `subfolders_expanded` |
| `set_theme` | `dark` (bool) |
| `set_panels` | `sidebar`, `inspector`, `assistant`, `filter_bar` (bool) |
| `select` | `mode`: `single`, `add`, `all`, `clear`, `next`, `prev`; `item_ids` |
| `viewer` | `action`: `open`, `close`, `fullscreen`, `loupe`, `loupe_zoom`, `zoom`, `fit`, `rotate`, `flip`, `slideshow`, `compare`; `item_id`, `compare_item_id`, `value` |
| `mutate_items` | `item_ids` (default: selection), `rating` 0–5, `favourite`, `seen`, `add_tags`, `remove_tags`, `rename`, `annotation`, `url`, `add_folder`, `trash`, `restore` |
| `auto_tag` | `item_ids` (default: selection) |
| `open_settings` | `tab`: `general`, `appearance`, `viewer`, `auto_tagging`, `plugins`, `mcp`, `shortcuts` |
| `update_setting` | `key`, `value` (e.g. `viewer_wheel_mode`, `viewer_loupe_zoom`, `sticky_multiselect`, `auto_tag_general_threshold`, `auto_tag_on_import`) |
| `manage_plugin` | `action` (`list`, `reload`, `enable`, `disable`, `run`), `plugin_id`, `action_id` |

Tag removal (`remove_tags`) matches the exact tag name first, then the first tag whose name starts
with the given text, so use full tag names.

Suzaku has no filter for file size, pixel resolution or maximum rating. Plugins here that target
"large", "high-res" or "0★" items use sort order instead and say so in their descriptions.

## Tooling

```sh
pip install jsonschema           # once
python3 tools/build_catalog.py   # regenerate catalog.json after changing a plugin
python3 tools/validate.py        # schema, catalog sync, and smoke-test every script hook
```

`schema/plugin.schema.json` checks every `AppAction` shape strictly, including unknown keys.
`schema/catalog.schema.json` describes `catalog.json`.
