# Batch Curation Macros

Adds two one-click declarative curation shortcuts to **Suzaku Desktop** (`ToolbarAction`, `BatchMacro`):

- **Open Untagged Triage (`triage-untagged`):** Jumps straight to all untagged items in the library (`navigate` → `untagged`).
- **Show 4★+ Favorites (`top-favorites`):** Applies a filter for 4-star and higher favorites across the library (`set_filter` with `min_rating: 4` and `favourite_only: true`).

## Usage

1. Install **Batch Curation Macros** from **Settings → Plugins → Plugin Store** in Suzaku Desktop (available for standalone Store installation once the unbundling PR lands in `Fredddi43/suzaku`; earlier builds bundle it directly).
2. Enable the plugin in **Settings → Plugins**.
3. Run either macro from the toolbar plugin-actions menu, **Settings → Plugins**, the Assistant, or MCP.
