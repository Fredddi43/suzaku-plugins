# suzaku-plugins

Plugin catalog, manifest schema and tooling for **Suzaku Desktop**. Every plugin here is
original code written for Suzaku's own `plugin.json` format and `AppAction` engine.

No plugin needs anything installed: each action is either **declarative** (one `AppAction` or a
multi-step `actions` list that Suzaku runs in-process) or a **sandboxed WebAssembly module**
compiled from the Rust source that ships next to it. There are no scripts in this repo.

## Plugins

| Plugin | Version | Runs as | Capabilities | What it does |
|---|---|---|---|---|
| [`quick-triage-macros`](plugins/quick-triage-macros) | 2.0.0 | declarative | BatchMacro, ToolbarAction | Untagged triage, unseen queue (0★ first), 4★+ favorites, videos by size, portrait reference pack, unsorted inbox |
| [`curation-sprint`](plugins/curation-sprint) | 2.0.0 | declarative | BatchMacro, ToolbarAction, ContextMenu | Unseen videos/images, favorite images by file size, mark selection reviewed, clear & reset workspace |
| [`color-mood-filters`](plugins/color-mood-filters) | 2.0.0 | declarative | ToolbarAction, BatchMacro | High-rating portraits, landscape cinematography, GIF loop deck, recent imports, golden hour / deep blue / noir color moods |
| [`comfyui-prompt-tagger`](plugins/comfyui-prompt-tagger) | 1.1.0 | declarative | AutoTagger, InspectorPanel, ContextMenu | Runs the prompt extractor / auto-tagger on the selection; flags items for prompt review |
| [`library-stats-exporter`](plugins/library-stats-exporter) | 2.0.0 | wasm (105 KiB) | ToolbarAction, WasmModule | View summary, filter breakdown and selection report toasts; fixes an empty view; opens or compares the selection in the viewer |
| [`batch-tag-cleanup`](plugins/batch-tag-cleanup) | 2.0.0 | wasm (108 KiB) | ContextMenu, InspectorPanel, WasmModule | Strips retired tags (from `rules.json`, compiled in) from the selection and marks it; previews and checks the rules; filters to cleaned items |
| [`nord-arctic-theme`](plugins/nord-arctic-theme) | 1.1.0 | theme | ThemeOverride | Polar slate surfaces, frost-cyan accent |
| [`tokyo-night-theme`](plugins/tokyo-night-theme) | 1.0.0 | theme | ThemeOverride | Deep indigo ink, sakura-pink accent, cyan fills |
| [`catppuccin-mocha-theme`](plugins/catppuccin-mocha-theme) | 1.0.0 | theme | ThemeOverride | Warm espresso surfaces, lavender accent, mauve fills |
| [`solarized-studio-theme`](plugins/solarized-studio-theme) | 1.0.0 | theme | ThemeOverride | Low-fatigue deep teal, amber accent, teal fills |

The theme palettes are original color choices inspired by the moods their names suggest; they
do not reuse the hex values of the similarly named editor themes.

[`catalog.json`](catalog.json) lists every plugin with its id, name, version, path,
capabilities, description, raw `manifest_url` and the raw URL of every file in the plugin folder.
Suzaku does not read the catalog; it is there for browsing.

## Install

Suzaku loads plugins from `<data_dir>/plugins/<plugin-id>/plugin.json` (the folder next to
Suzaku's library database). Every installed plugin starts **disabled** until you turn it on in
**Settings → Plugins**.

- **From this repo:** Settings → Plugins → **Install from URL**, click *Use official repo* (or
  enter `Fredddi43/suzaku-plugins`) and install. Suzaku shallow-clones the repo with `git` and
  copies every folder under `plugins/` that has a `plugin.json`, including `plugin.wasm`.
  Without `git` installed, Suzaku can only fetch a single `plugin.json` from GitHub, which is not
  enough for this repo; use the folder route instead.
- **One plugin from a folder:** download or clone the repo, then Settings → Plugins →
  **Install from Folder…** and pick e.g. `plugins/curation-sprint/`. Or copy the folder into
  the plugins folder yourself (**Open Plugins Folder**) and click **Reload**.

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
| `AutoTagger`, `BatchMacro`, `WasmModule` | Badges shown in Settings → Plugins (`WasmModule` shows as "WASM") |

All actions can also be run from Settings → Plugins, the Assistant and MCP (`manage_plugin`).
MCP refuses only external `command` hooks, which no plugin here uses.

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
      "description": "4★+ portraits, best first, from a clean slate.",
      "actions": [
        { "type": "navigate", "target": "all" },
        { "type": "clear_filters" },
        { "type": "set_sort", "key": "rating", "dir": "desc" },
        { "type": "set_filter", "min_rating": 4, "orientation": "portrait" }
      ]
    }
  ]
}
```

- `id`: lowercase letters, digits, `-` and `_`; make the folder name match it.
- Give each action exactly **one** of:
  - `action`: one `AppAction`;
  - `actions`: a list of `AppAction`s run in order. The first step that fails stops the macro
    with its error; otherwise the toast shows the last non-empty step message;
  - `wasm`: a `.wasm` module path relative to the plugin folder (add the `WasmModule` capability).

  Suzaku checks them in that order (`actions`, then `action`, then `wasm`) and runs only the first
  one present.
- Suzaku skips a manifest that does not parse, without an error message, and an unknown
  capability name breaks the whole manifest. A misspelled `AppAction` key (e.g.
  `favorite_only`) is silently ignored. Run `tools/validate.py` before publishing.

### WebAssembly plugins

Use a wasm module when an action has to look at the live state and decide what to do. Suzaku
runs it with `phoenix-wasm`, a pure interpreter sandbox:

- **No imports at all:** no files, network, clock or WASI. A module that imports anything is
  rejected. Data a plugin needs (like `batch-tag-cleanup`'s `rules.json`) is compiled in with
  `include_str!`; change it and rebuild.
- 50 M fuel units per call, 32 MiB memory, 4 MiB of JSON in and out, 8 MiB module size (this
  repo's validator holds modules under 4 MiB). Each call gets a fresh instance.
- It runs on a background thread; the toast says "Running …" until the reply arrives.

The module exports `memory`, `suzaku_alloc(len: i32) -> i32`,
`suzaku_run(ptr: i32, len: i32) -> i64` (returns `out_ptr << 32 | out_len`) and optionally
`suzaku_dealloc(ptr: i32, len: i32)`. Suzaku passes

```json
{ "plugin_id": "my-plugin", "action_id": "best-portraits", "state": { "...": "live state snapshot" } }
```

and expects

```json
{ "toast": "Done", "actions": [ { "type": "clear_filters" }, { "type": "set_filter", "unseen_only": true } ] }
```

- `actions` run in order after the module returns, and **each action's result message replaces
  the toast**. A plugin that only reports should return `"actions": []`.
- If any entry in `actions` does not deserialize as an `AppAction`, the whole list is dropped
  silently. `manage_plugin` actions returned by a module are ignored.
- `state` keys: `library_name`, `total_items`, `matching_items`, `active_view`, `active_folder`
  (`id`, `name`, `item_count`, `path`), `search_query`, `layout_mode`, `grid_columns`,
  `sort_key`, `sort_dir`, `dark_theme`, `subfolders_expanded`, `selected_item`,
  `selected_count`, `selected_ids` (first 64 only), `viewer`, `filters`, `panels`, `plugins`.
  `active_view`, `layout_mode`, `sort_key`, `sort_dir` and `filters.orientation` are Rust enum
  names such as `AllItems` or `CreatedAt`. The snapshot has no per-item tags, names or sizes.
  To act on the whole selection, omit `item_ids`.

The two wasm plugins here are small, self-contained crates (`Cargo.toml` + `src/lib.rs`) in one
Cargo workspace at the repo root. Copy one as a template. Build all of them with:

```sh
rustup target add wasm32-unknown-unknown     # once
tools/build_wasm.sh                           # cargo build --release --target wasm32-unknown-unknown,
                                              # then copies each module to plugins/<id>/plugin.wasm
```

The release profile (`opt-level = "z"`, `lto`, `codegen-units = 1`, `panic = "abort"`,
`strip`) keeps each module around 110 KB. Use plain `wasm32-unknown-unknown`, not WASI or
`wasm-bindgen`: both add imports the sandbox rejects. `cargo test` runs the plugins' unit tests
on the host.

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
python3 tools/validate.py        # schemas, wasm modules, no scripts, catalog sync
python3 tools/validate.py --phoenix ../phoenix   # also run every wasm action in Suzaku's sandbox
```

`tools/validate.py` checks every manifest against `schema/plugin.schema.json` (every `AppAction`
shape strictly, including unknown keys, for `action` and every `actions` step),
that no script files exist under `plugins/`, and that every wasm module is a regular
`\0asm` version-1 file under 4 MiB with no imports, the ABI exports and its Rust source next to
it. With `--phoenix <Suzaku checkout>` it also runs each wasm action through `phoenix-wasm`'s
`run_plugin` example with several state payloads and checks every reply against the same
`AppAction` schema. `schema/catalog.schema.json` describes
`catalog.json`.
