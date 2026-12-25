# suzaku-plugins

[![CI](https://github.com/Fredddi43/suzaku-plugins/actions/workflows/ci.yml/badge.svg)](https://github.com/Fredddi43/suzaku-plugins/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Official MIT-licensed plugin catalog, manifest schema, and WebAssembly plugin workspace for **[Suzaku Desktop](https://github.com/Fredddi43/suzaku)** ([Plugin Directory](https://fredddi43.github.io/suzaku/plugins.html)).

Every plugin here is original code written for Suzaku's `plugin.json` manifest format and `AppAction` engine. No plugin requires external script runtimes: each plugin activates a Suzaku capability, runs **declarative** `AppAction` macros in-process, applies a theme override, or runs a **sandboxed WebAssembly module** compiled from the Rust source next to it.

## Install in Suzaku Desktop

Every installed plugin starts **disabled** until you turn it on in **Settings → Plugins**.

1. **Plugin Store inside Suzaku Desktop:** Open **Settings → Plugins → Plugin Store** in Suzaku Desktop to browse and install plugins from configured plugin sources.
2. **Add the official source via deep link:** Open the link below to prefill **Settings → Plugins → Plugin Sources** with the official Suzaku Plugin Store feed, then click **Add Source URL** to add it:
   ```text
   suzaku://add-plugin-source?url=https://fredddi43.github.io/suzaku/plugins-source.json
   ```
3. **Install from URL or local folder:**
   - **Settings → Plugins → Install from URL:** Click *Use official repo* (or enter `Fredddi43/suzaku-plugins`) to shallow-clone and install plugins via `git`.
   - **Settings → Plugins → Install from Folder…:** Clone or download this repository and pick any folder under `plugins/<id>/`, or copy it into `<data_dir>/plugins/<id>/` and click **Reload**.

[`catalog.json`](catalog.json) is this repository's raw manifest index (listing each plugin's metadata, `manifest_url`, and file URLs for browsing and tooling); Suzaku's Plugin Store consumes the `plugins-source.json` feed linked above.

## Plugins

| Name | ID | Version | Capabilities | Description |
|---|---|---|---|---|
| [Batch Curation Macros](plugins/batch-curation-macros) | `batch-curation-macros` | 1.1.0 | `BatchMacro`, `ToolbarAction` | One-click curation shortcuts: open untagged triage and filter 4★+ favorites |
| [Batch Tag Cleanup](plugins/batch-tag-cleanup) | `batch-tag-cleanup` | 2.0.0 | `ContextMenu`, `InspectorPanel`, `WasmModule` | Sandboxed WASM plugin that strips retired tags (compiled from `rules.json`), marks cleaned items, previews rules, and filters cleaned items |
| [Catppuccin Mocha Theme](plugins/catppuccin-mocha-theme) | `catppuccin-mocha-theme` | 1.0.0 | `ThemeOverride` | Warm espresso dark surfaces with lavender accents and mauve fills |
| [Color & Mood Filters](plugins/color-mood-filters) | `color-mood-filters` | 2.0.0 | `ToolbarAction`, `BatchMacro` | Declarative visual mood presets: high-rating portraits, landscape cinematography, GIF loop deck, recent imports, golden hour, deep blue, and noir |
| [ComfyUI & A1111 Prompt Extractor](plugins/comfyui-prompt-extractor) | `comfyui-prompt-extractor` | 1.2.0 | `InspectorPanel`, `AutoTagger`, `RunnerPanel` | Native PNG/JPEG/WebP positive-prompt extractor runner and interactive tag review (`extract_prompt_tags`); only selected tags are saved |
| [ComfyUI & SD Prompt Tagger](plugins/comfyui-prompt-tagger) | `comfyui-prompt-tagger` | 1.1.0 | `AutoTagger`, `InspectorPanel`, `ContextMenu` | Declarative helper shortcuts to run `auto_tag` on the selection or flag items with `prompt-review` for manual follow-up |
| [Curation Sprint](plugins/curation-sprint) | `curation-sprint` | 2.0.0 | `BatchMacro`, `ToolbarAction`, `ContextMenu` | Review-session macros: unseen videos/images, largest favorite images first, mark selection reviewed, and full workspace reset |
| [Funscript Player & Devices](plugins/funscript) | `funscript` | 1.0.0 | `InspectorPanel`, `DeviceControl`, `RunnerPanel` | Plays `.funscript` files with videos (heatmap, live graph, sync offset, load-from-anywhere) and syncs The Handy or Intiface devices |
| [Library Stats](plugins/library-stats-exporter) | `library-stats-exporter` | 2.0.0 | `ToolbarAction`, `WasmModule` | Sandboxed WASM plugin for view summaries, filter breakdowns, selection reports, fixing empty views, and opening/comparing selected items in the viewer |
| [Nord Arctic Theme](plugins/nord-arctic-theme) | `nord-arctic-theme` | 1.1.0 | `ThemeOverride` | Polar-slate dark surfaces with frost-cyan accents |
| [Quick Triage Macros](plugins/quick-triage-macros) | `quick-triage-macros` | 2.0.0 | `BatchMacro`, `ToolbarAction` | Daily triage shortcuts: untagged triage, unseen queue (0★ first), 4★+ favorites, videos by size, portrait reference pack, and unsorted inbox |
| [Solarized Studio Theme](plugins/solarized-studio-theme) | `solarized-studio-theme` | 1.0.0 | `ThemeOverride` | Low-fatigue deep-teal dark surfaces with amber accents and teal fills |
| [Suzaku Autotagger](plugins/wd3-auto-tagger) | `wd3-auto-tagger` | 2.0.0 | `AutoTagger`, `BatchMacro`, `RunnerPanel` | Local ONNX auto-tagging with WD v3, SigLIP2, and PixAI models: image/video batch passes, thresholds, label policy, folder rules, model downloads, and rollback |
| [Tokyo Night Theme](plugins/tokyo-night-theme) | `tokyo-night-theme` | 1.0.0 | `ThemeOverride` | Deep indigo-ink dark surfaces with sakura-pink accents and cyan fills |

> **Note on unbundled Suzaku plugins:** [`funscript`](plugins/funscript), [`wd3-auto-tagger`](plugins/wd3-auto-tagger), [`comfyui-prompt-extractor`](plugins/comfyui-prompt-extractor), and [`batch-curation-macros`](plugins/batch-curation-macros) are being unbundled from Suzaku Desktop into this repository and will be installable standalone from **Settings → Plugins → Plugin Store** once the unbundling PR lands in [`Fredddi43/suzaku`](https://github.com/Fredddi43/suzaku) (earlier Suzaku Desktop builds still bundle them directly).
>
> **Note on prompt plugins:** [`comfyui-prompt-extractor`](plugins/comfyui-prompt-extractor) activates Suzaku's native PNG/JPEG/WebP prompt-metadata runner panel and interactive review (`extract_prompt_tags`), while [`comfyui-prompt-tagger`](plugins/comfyui-prompt-tagger) provides quick context-menu actions (`auto_tag` and flagging items with `prompt-review`).
>
> **Note on theme plugins:** `accent` and `accent_fill` apply in both light and dark appearances; `bg`, `surface`, `sidebar`, and `card` apply in dark appearance. Enable one theme plugin at a time. All theme palettes are original color choices inspired by the moods their names suggest and do not copy third-party editor theme hex values.

## Capabilities

Capabilities are declared per plugin in `plugin.json`:

| Capability | Effect in Suzaku Desktop |
|---|---|
| `ToolbarAction` | Lists plugin actions in the toolbar's plugin-actions menu |
| `ContextMenu` | Lists plugin actions in the item right-click menu |
| `InspectorPanel` | Shows plugin controls/actions in the Inspector's PLUGINS section |
| `RunnerPanel` | Exposes a runner panel behind the toolbar **Plugins** button (run, progress, cancel) |
| `DeviceControl` | Enables hardware device control integrations (such as funscript devices) |
| `ThemeOverride` | Applies `theme_override` color tokens while enabled |
| `AutoTagger`, `BatchMacro`, `WasmModule` | Permission and category badges shown in **Settings → Plugins** |

All declarative and WASM actions can also be invoked from **Settings → Plugins**, the built-in Assistant, and MCP (`manage_plugin`).

## Building WASM Plugins

The WebAssembly plugins live in a single Cargo workspace at the repository root (`Cargo.toml`). Suzaku runs `.wasm` modules inside its pure-interpreter sandbox (`phoenix-wasm`) with strict limits:

- **Zero imports:** No filesystem, network, clock, or WASI imports. Modules with any import are rejected. Static data (such as `batch-tag-cleanup`'s `rules.json`) is embedded at compile time with `include_str!`.
- **Sandbox caps:** 50M fuel units per call, 32 MiB memory, 4 MiB JSON input/output, and modules validated under 4 MiB in this repo.
- **ABI exports:** `memory`, `suzaku_alloc(len: i32) -> i32`, `suzaku_run(ptr: i32, len: i32) -> i64` (returning `(out_ptr << 32) | out_len`), and optionally `suzaku_dealloc(ptr: i32, len: i32)`.

Build every WASM plugin and run the workspace unit tests:

```sh
rustup target add wasm32-unknown-unknown   # once
cargo test --locked --workspace            # run unit tests on host
sh tools/build_wasm.sh                     # build release .wasm and copy to plugins/<id>/plugin.wasm
```

Use plain `wasm32-unknown-unknown` (not WASI or `wasm-bindgen`, which introduce imports the sandbox rejects).

## Writing & Contributing a Plugin

Contributions are welcome under the repository's [MIT License](LICENSE). Please follow these guidelines:

- **Clean-room original work:** Submit original manifests, Rust source, and theme palettes that you have the right to license under MIT.
- **No scripts under `plugins/`:** Only declarative `AppAction` manifests, theme overrides, documentation, and Rust-to-WASM modules (shipped alongside their `Cargo.toml` and `src/lib.rs`) are accepted.
- **Manifest format:** Place your plugin in `plugins/<id>/plugin.json` matching [`schema/plugin.schema.json`](schema/plugin.schema.json). Use lowercase letters, digits, `-`, and `_` for `id`, and match the folder name to `id`.
- **Action rules:** Each entry in `actions` must specify exactly one of `action` (single `AppAction`), `actions` (ordered multi-step macro), or `wasm` (relative `.wasm` path, paired with `"WasmModule"` in `capabilities`).

### `AppAction` reference

Internally tagged by `"type"` (snake_case). Optional fields may be omitted.

| `type` | Fields |
|---|---|
| `get_app_state` | — |
| `navigate` | `target`: `all`, `recent`, `unsorted`, `untagged`, `trash`, `duplicates`, `tags`, `back`, `forward`, `folder:<id or name>`, `smart:<id or name>` |
| `set_search` | `query` (empty string clears) |
| `clear_filters` | — |
| `set_filter` | `add_tags`, `remove_tags`, `exclude_tags`; `min_rating` (1–5); `kinds` (`image`, `video`, `gif`/`animated_image`, `other`); `extensions`; `color` (`red`, `orange`, `yellow`, `green`, `cyan`, `blue`, `purple`, `pink`, `mono`); `orientation` (`portrait`, `landscape`, `square`); `favourite_only`, `unseen_only`, `include_subfolders` |
| `set_sort` | `key`: `created`, `modified`, `name`, `size`, `rating`, `random`; `dir`: `asc` / `desc` |
| `set_layout` | `mode` (`justified`, `grid`, `masonry`, `list`), `columns` (2–10), `show_captions`, `subfolders_expanded` |
| `set_theme` | `dark` (bool) |
| `set_panels` | `sidebar`, `inspector`, `assistant`, `filter_bar` (bool) |
| `select` | `mode`: `single`, `add`, `all`, `clear`, `next`, `prev`; `item_ids` |
| `viewer` | `action`: `open`, `close`, `fullscreen`, `loupe`, `loupe_zoom`, `zoom`, `fit`, `rotate`, `flip`, `slideshow`, `compare`; `item_id`, `compare_item_id`, `value` |
| `mutate_items` | `item_ids` (default: selection), `rating` (0–5), `favourite`, `seen`, `add_tags`, `remove_tags`, `rename`, `annotation`, `url`, `add_folder`, `trash`, `restore` |
| `auto_tag` | `item_ids` (default: selection) |
| `extract_prompt_tags` | `item_ids` (default: selection) |
| `open_settings` | `tab`: `general`, `appearance`, `viewer`, `auto_tagging`, `plugins`, `mcp`, `shortcuts` |
| `update_setting` | `key`, `value` |
| `manage_plugin` | `action` (`list`, `reload`, `enable`, `disable`, `run`), `plugin_id`, `action_id` |

### Validation before opening a PR

```sh
python3 -m pip install "jsonschema>=4.20,<5"       # once
python3 tools/build_catalog.py                     # regenerate catalog.json
python3 tools/validate.py                          # validate schemas, WASM modules, file paths, and catalog sync
python3 tools/validate.py --suzaku ../suzaku       # optional: execute every WASM action in Suzaku's sandbox
```

## License

This repository and all plugins in it are licensed under the [MIT License](LICENSE).
