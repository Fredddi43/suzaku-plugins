# suzaku-plugins

Official plugin catalog, manifest schema, and templates for **Suzaku Desktop**.

Suzaku Desktop loads plugins from `<data_dir>/plugins/<plugin-id>/plugin.json` and supports installing plugins from:
1. **Local file or folder** (`Settings → Plugins → Install from File / Folder…`)
2. **Any Git repository or raw `plugin.json` URL** (`Settings → Plugins → Install from URL`, including third-party GitHub/GitLab/self-hosted repos — not limited to this repository)

## Included Plugins

| Plugin ID | Capabilities | Description |
|---|---|---|
| `comfyui-prompt-tagger` | `AutoTagger`, `InspectorPanel`, `ContextMenu` | Extracts ComfyUI / Stable Diffusion prompt metadata into staged tag suggestions |
| `quick-triage-macros` | `BatchMacro`, `ToolbarAction` | One-click views for untagged triage and 4★+ favorites |
| `nord-arctic-theme` | `ThemeOverride` | Example community theme-override plugin (arctic slate surfaces with frost cyan accents) |
| `library-stats-exporter` | `CommandHook`, `ToolbarAction` | Example out-of-process Python hook reading JSON state on stdin and returning a toast/action list |

## Manifest Schema (`plugin.json`)

See [`schema/plugin.schema.json`](./schema/plugin.schema.json) for the full JSON Schema.

External script hooks (`command`) receive JSON on `stdin`:

```json
{
  "plugin_id": "library-stats-exporter",
  "action_id": "summarize-view",
  "state": { "...": "..." }
}
```

And write JSON to `stdout` (10 s wall-clock timeout):

```json
{
  "toast": "Summary complete",
  "actions": []
}
```

> All user-installed plugins default to **off** until explicitly enabled in `Settings → Plugins`.
