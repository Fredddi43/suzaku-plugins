# Suzaku Autotagger (`wd3-auto-tagger`)

Enables local ONNX auto-tagging in **Suzaku Desktop** using WD v3, SigLIP2, and PixAI tagging models.

## Features

- **Local ONNX inference:** Runs tagging locally on images and videos with no external API required.
- **Batch runner panel:** Open from the **Plugins** toolbar button to run tagging passes, track progress, cancel runs, or roll a completed run back.
- **Policy & threshold controls:** Configure general/character confidence thresholds, label policy rules, and per-folder tagging rules.
- **Model manager:** Download and switch between supported local tagging models directly inside Suzaku Desktop.
- **Quick review action:** Run **Auto-Tag Selected Items** (`tag-selected`) to preview and confirm predicted tags on the current selection before saving.

## Usage

1. Install **Suzaku Autotagger** from **Settings → Plugins → Plugin Store** in Suzaku Desktop (available for standalone Store installation once the unbundling PR lands in `Fredddi43/suzaku`; earlier builds bundle it directly).
2. Enable the plugin in **Settings → Plugins**.
3. Open the **Plugins** runner panel in the toolbar to download a model and run batch passes, or trigger **Auto-Tag Selected Items** on any selection.
