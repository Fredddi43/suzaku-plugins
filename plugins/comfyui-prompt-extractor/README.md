# ComfyUI & A1111 Prompt Extractor

Activates Suzaku Desktop's native prompt-metadata extractor for PNG, JPEG, and WebP files created with **ComfyUI** or **Automatic1111** (Stable Diffusion WebUI).

## Features

- **Positive prompt parsing:** Reads embedded ComfyUI workflow graphs and Automatic1111 parameter blocks without running a neural network model.
- **Interactive tag review:** Triggers `extract_prompt_tags` (**Review prompt tags…**) so you preview candidate words and save only the tags you select.
- **Batch runner & Inspector integration:** Available from both the **Plugins** runner panel and the item Inspector.

## Usage

1. Install **ComfyUI & A1111 Prompt Extractor** from **Settings → Plugins → Plugin Store** in Suzaku Desktop (available for standalone Store installation once the unbundling PR lands in `Fredddi43/suzaku`; earlier builds bundle it directly).
2. Enable the plugin in **Settings → Plugins**.
3. Open the **Plugins** runner button in the toolbar or click **Review prompt tags…** from the Inspector on selected images.

## Difference from `comfyui-prompt-tagger`

- **`comfyui-prompt-extractor`** enables Suzaku's native prompt-metadata extraction runner panel and interactive positive-prompt tag review (`extract_prompt_tags`).
- **`comfyui-prompt-tagger`** is a separate lightweight macro plugin that exposes context-menu shortcuts to run `auto_tag` on the selection or flag items with a `prompt-review` tag for manual follow-up.
